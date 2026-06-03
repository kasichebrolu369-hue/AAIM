"""
Alert Notification Service
Handles email, webhook, and in-app notifications for alerts
Loads configuration from environment variables via .env file
"""

import json
import logging
from datetime import datetime
from typing import Dict, List, Optional
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import asyncio
import aiohttp
from ..config import AlertNotificationConfig, get_alert_config

logger = logging.getLogger(__name__)


class AlertNotificationService:
    """Service for sending alert notifications via multiple channels
    
    Configuration loaded from environment variables:
    - SMTP_SERVER: SMTP server address (default: smtp.gmail.com)
    - SMTP_PORT: SMTP port (default: 587)
    - SMTP_USER: SMTP username
    - SMTP_PASSWORD: SMTP password
    - FROM_EMAIL: From email address
    - WEBHOOK_URL: Webhook URL for HTTP notifications
    - SLACK_WEBHOOK: Slack webhook URL
    """

    def __init__(self, config: Optional[Dict] = None):
        """Initialize with optional config dict or load from environment
        
        Args:
            config: Optional configuration dictionary. If not provided,
                   loads from environment variables via .env file
        """
        if config is not None:
            # Use provided config (for testing or custom setup)
            self.config = config
            self.smtp_server = config.get("smtp_server", "smtp.gmail.com")
            self.smtp_port = config.get("smtp_port", 587)
            self.smtp_user = config.get("smtp_user")
            self.smtp_password = config.get("smtp_password")
            self.from_email = config.get("from_email", "alerts@aaim-system.local")
            self.webhook_url = config.get("webhook_url")
            self.slack_webhook = config.get("slack_webhook")
        else:
            # Load from environment variables
            env_config = get_alert_config()
            self.config = env_config.to_dict()
            self.smtp_server = env_config.smtp_server
            self.smtp_port = env_config.smtp_port
            self.smtp_user = env_config.smtp_user
            self.smtp_password = env_config.smtp_password
            self.from_email = env_config.from_email
            self.webhook_url = env_config.webhook_url
            self.slack_webhook = env_config.slack_webhook
            logger.info(f"Alert Notification Service configured from environment: {env_config}")

    async def send_notification(
        self,
        alert_type: str,
        severity: str,
        title: str,
        description: str,
        recipients: List[str] = None,
        metadata: Dict = None,
        channels: List[str] = None,
    ) -> Dict:
        """
        Send alert notification through multiple channels

        Args:
            alert_type: Type of alert (e.g., 'cpu_high', 'memory_critical')
            severity: Alert severity (critical, warning, info)
            title: Alert title
            description: Alert description
            recipients: Email recipients
            metadata: Additional alert metadata
            channels: List of channels to use (email, webhook, slack, in_app)

        Returns:
            Dict with notification status for each channel
        """
        if channels is None:
            channels = ["in_app"]

        metadata = metadata or {}
        recipients = recipients or []

        results = {
            "timestamp": datetime.utcnow().isoformat(),
            "alert_type": alert_type,
            "severity": severity,
            "channels": {},
        }

        tasks = []

        if "email" in channels and recipients:
            tasks.append(
                self._send_email(title, description, recipients, severity, metadata)
            )

        if "webhook" in channels and self.webhook_url:
            tasks.append(self._send_webhook(alert_type, title, description, metadata))

        if "slack" in channels and self.slack_webhook:
            tasks.append(
                self._send_slack(alert_type, severity, title, description, metadata)
            )

        if "in_app" in channels:
            tasks.append(self._create_in_app_notification(alert_type, title, metadata))

        # Execute all notification tasks
        if tasks:
            notification_results = await asyncio.gather(*tasks, return_exceptions=True)
            for i, result in enumerate(notification_results):
                if isinstance(result, Exception):
                    logger.error(f"Notification error: {result}")
                    results["channels"][channels[i]] = {"status": "failed", "error": str(result)}
                else:
                    results["channels"][channels[i]] = result

        return results

    async def _send_email(
        self, subject: str, body: str, recipients: List[str], severity: str, metadata: Dict
    ) -> Dict:
        """Send email notification (runs SMTP in thread to avoid blocking event loop)."""
        try:
            if not self.smtp_user or not self.smtp_password:
                return {"status": "skipped", "reason": "SMTP credentials not configured"}

            # Create message
            msg = MIMEMultipart("alternative")
            msg["Subject"] = f"[{severity.upper()}] {subject}"
            msg["From"] = self.from_email
            msg["To"] = ", ".join(recipients)

            # HTML body
            html = self._create_html_email(subject, body, severity, metadata)
            msg.attach(MIMEText(body, "plain"))
            msg.attach(MIMEText(html, "html"))

            # Run synchronous SMTP in a thread executor so it doesn't block the event loop
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                self._smtp_send,
                recipients,
                msg.as_string(),
            )

            logger.info(f"Email notification sent to {recipients}")
            return {"status": "sent", "recipients": recipients}

        except Exception as e:
            logger.error(f"Email notification failed: {e}")
            return {"status": "failed", "error": str(e)}

    def _smtp_send(self, recipients: List[str], msg_string: str):
        """Synchronous SMTP send (called from thread executor)."""
        with smtplib.SMTP(self.smtp_server, self.smtp_port, timeout=10) as server:
            server.starttls()
            server.login(self.smtp_user, self.smtp_password)
            server.sendmail(self.from_email, recipients, msg_string)

    async def _send_webhook(
        self, alert_type: str, title: str, description: str, metadata: Dict
    ) -> Dict:
        """Send webhook notification"""
        try:
            if not self.webhook_url:
                return {"status": "skipped", "reason": "Webhook URL not configured"}

            payload = {
                "timestamp": datetime.utcnow().isoformat(),
                "alert_type": alert_type,
                "title": title,
                "description": description,
                "metadata": metadata,
            }

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.webhook_url,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as resp:
                    if resp.status == 200:
                        logger.info(f"Webhook notification sent to {self.webhook_url}")
                        return {"status": "sent", "url": self.webhook_url}
                    else:
                        return {
                            "status": "failed",
                            "error": f"HTTP {resp.status}",
                        }

        except Exception as e:
            logger.error(f"Webhook notification failed: {e}")
            return {"status": "failed", "error": str(e)}

    async def _send_slack(
        self, alert_type: str, severity: str, title: str, description: str, metadata: Dict
    ) -> Dict:
        """Send Slack notification"""
        try:
            if not self.slack_webhook:
                return {"status": "skipped", "reason": "Slack webhook not configured"}

            # Color based on severity
            color_map = {"critical": "danger", "warning": "warning", "info": "#36a64f"}
            color = color_map.get(severity.lower(), "good")

            payload = {
                "attachments": [
                    {
                        "color": color,
                        "title": title,
                        "text": description,
                        "fields": [
                            {"title": "Alert Type", "value": alert_type, "short": True},
                            {"title": "Severity", "value": severity.upper(), "short": True},
                            {
                                "title": "Timestamp",
                                "value": datetime.utcnow().isoformat(),
                                "short": False,
                            },
                        ],
                        "footer": "AAIM Alert System",
                    }
                ]
            }

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.slack_webhook,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as resp:
                    if resp.status == 200:
                        logger.info("Slack notification sent")
                        return {"status": "sent"}
                    else:
                        return {"status": "failed", "error": f"HTTP {resp.status}"}

        except Exception as e:
            logger.error(f"Slack notification failed: {e}")
            return {"status": "failed", "error": str(e)}

    async def _create_in_app_notification(self, alert_type: str, title: str, metadata: Dict) -> Dict:
        """Create in-app notification"""
        try:
            # This would typically store in database or cache
            notification = {
                "id": f"notif_{datetime.utcnow().timestamp()}",
                "alert_type": alert_type,
                "title": title,
                "timestamp": datetime.utcnow().isoformat(),
                "read": False,
                "metadata": metadata,
            }
            logger.info(f"In-app notification created: {notification['id']}")
            return {"status": "created", "id": notification["id"]}
        except Exception as e:
            logger.error(f"In-app notification creation failed: {e}")
            return {"status": "failed", "error": str(e)}

    def _create_html_email(
        self, subject: str, body: str, severity: str, metadata: Dict
    ) -> str:
        """Create HTML email body"""
        severity_colors = {
            "critical": "#d32f2f",
            "warning": "#f57c00",
            "info": "#1976d2",
        }
        color = severity_colors.get(severity.lower(), "#666")

        html = f"""
        <html>
            <head>
                <style>
                    body {{ font-family: Arial, sans-serif; }}
                    .container {{ max-width: 600px; margin: 0 auto; }}
                    .header {{ background-color: {color}; color: white; padding: 20px; border-radius: 5px; }}
                    .content {{ padding: 20px; border: 1px solid #ddd; }}
                    .footer {{ padding: 10px; font-size: 12px; color: #666; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <h2>{subject}</h2>
                        <p>Severity: <strong>{severity.upper()}</strong></p>
                    </div>
                    <div class="content">
                        <p>{body}</p>
                        <h4>Additional Details:</h4>
                        <ul>
                            {"".join([f"<li>{k}: {v}</li>" for k, v in metadata.items()])}
                        </ul>
                    </div>
                    <div class="footer">
                        <p>AAIM Alert System - {datetime.utcnow().isoformat()}</p>
                    </div>
                </div>
            </body>
        </html>
        """
        return html
