#!/usr/bin/env python3
"""
AAIM Alert Email Relay Endpoint

This endpoint receives Grafana alerts and sends them via email
using your Gmail account without needing SMTP configured in Grafana.
"""

from fastapi import APIRouter, HTTPException, Request
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import json
import logging
import os

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/alerts", tags=["alerts"])

# Gmail SMTP configuration - loaded from environment
GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS", "smartbasavayya@gmail.com")
# NOTE: Use App Password, not regular password
# Generate at: https://myaccount.google.com/apppasswords
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "")

def send_email_alert(subject: str, body: str, to_email: str = GMAIL_ADDRESS):
    """Send alert via Gmail SMTP"""
    try:
        msg = MIMEMultipart()
        msg['From'] = GMAIL_ADDRESS
        msg['To'] = to_email
        msg['Subject'] = subject

        msg.attach(MIMEText(body, 'html'))

        # Gmail SMTP server
        server = smtplib.SMTP_SSL('smtp.gmail.com', 465)
        server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
        server.send_message(msg)
        server.quit()

        logger.info(f"Alert email sent to {to_email}")
        return True
    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        return False


@router.post("/webhook")
async def receive_grafana_alert(request: Request):
    """
    Receive Grafana alerts and relay via email
    
    This endpoint is configured as a webhook contact point in Grafana.
    When Grafana fires an alert, it sends the alert data here,
    and we forward it via email.
    """
    try:
        data = await request.json()
        
        # Parse Grafana webhook format
        alerts = data.get('alerts', [])
        
        if not alerts:
            logger.warning("Received empty alerts")
            return {"status": "ok", "message": "No alerts to process"}
        
        for alert in alerts:
            status = alert.get('status', 'unknown')
            labels = alert.get('labels', {})
            annotations = alert.get('annotations', {})
            
            alert_name = labels.get('alertname', 'Unknown Alert')
            severity = labels.get('severity', 'info')
            
            # Build email content
            subject = f"[{severity.upper()}] AAIM Alert: {alert_name}"
            
            body = f"""
            <html>
                <body style="font-family: Arial, sans-serif;">
                    <h2 style="color: {'red' if severity == 'critical' else 'orange' if severity == 'warning' else 'blue'};">
                        {alert_name}
                    </h2>
                    
                    <p><strong>Status:</strong> {status}</p>
                    <p><strong>Severity:</strong> {severity}</p>
                    
                    <h3>Details:</h3>
                    <table style="border-collapse: collapse; width: 100%;">
                        <tr style="background-color: #f2f2f2;">
                            <th style="border: 1px solid #ddd; padding: 8px;">Key</th>
                            <th style="border: 1px solid #ddd; padding: 8px;">Value</th>
                        </tr>
            """
            
            # Add labels
            for key, value in labels.items():
                body += f"""
                        <tr>
                            <td style="border: 1px solid #ddd; padding: 8px; font-weight: bold;">{key}</td>
                            <td style="border: 1px solid #ddd; padding: 8px;">{value}</td>
                        </tr>
                """
            
            body += """
                    </table>
                    
                    <h3>Annotations:</h3>
                    <ul>
            """
            
            for key, value in annotations.items():
                body += f"<li><strong>{key}:</strong> {value}</li>"
            
            body += """
                    </ul>
                    
                    <p style="color: #666; font-size: 12px; margin-top: 20px;">
                        This is an automated alert from AAIM system.
                    </p>
                </body>
            </html>
            """
            
            # Send email
            send_email_alert(subject, body)
        
        return {
            "status": "ok",
            "message": f"Processed {len(alerts)} alerts",
            "alerts_processed": len(alerts)
        }
    
    except Exception as e:
        logger.error(f"Error processing Grafana alert: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/webhook/test")
async def test_webhook():
    """Test endpoint for webhook connectivity"""
    logger.info("Webhook test received")
    return {
        "status": "ok",
        "message": "Webhook endpoint is operational",
        "endpoint": "/alerts/webhook",
        "smtp_configured": GMAIL_APP_PASSWORD != "your-app-password-here"
    }
