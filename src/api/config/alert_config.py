"""
Alert Notification Service Configuration
Loads configuration from environment variables
"""

import os
import logging
from typing import Dict, Optional
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

# Load .env file if it exists
load_dotenv()


class AlertNotificationConfig:
    """Configuration for Alert Notification Service"""
    
    def __init__(self):
        """Initialize configuration from environment variables"""
        # SMTP Configuration
        self.smtp_server: str = os.getenv("SMTP_SERVER", "smtp.gmail.com")
        self.smtp_port: int = int(os.getenv("SMTP_PORT", "587"))
        self.smtp_user: Optional[str] = os.getenv("SMTP_USER")
        self.smtp_password: Optional[str] = os.getenv("SMTP_PASSWORD")
        self.from_email: str = os.getenv("FROM_EMAIL", "alerts@aaim-system.local")
        
        # Webhook Configuration
        self.webhook_url: Optional[str] = os.getenv("WEBHOOK_URL")
        
        # Slack Configuration
        self.slack_webhook: Optional[str] = os.getenv("SLACK_WEBHOOK")
        
        # Runtime Configuration
        self.enabled: bool = os.getenv("ALERT_NOTIFICATION_ENABLED", "true").lower() == "true"
        self.max_retries: int = int(os.getenv("ALERT_MAX_RETRIES", "3"))
        self.timeout_seconds: int = int(os.getenv("ALERT_TIMEOUT_SECONDS", "30"))
        self.batch_size: int = int(os.getenv("NOTIFICATION_BATCH_SIZE", "10"))
        
        # Logging
        self.log_level: str = os.getenv("LOG_LEVEL", "INFO")
    
    def to_dict(self) -> Dict:
        """Convert configuration to dictionary"""
        return {
            "smtp_server": self.smtp_server,
            "smtp_port": self.smtp_port,
            "smtp_user": self.smtp_user,
            "smtp_password": self.smtp_password,
            "from_email": self.from_email,
            "webhook_url": self.webhook_url,
            "slack_webhook": self.slack_webhook,
            "enabled": self.enabled,
            "max_retries": self.max_retries,
            "timeout_seconds": self.timeout_seconds,
            "batch_size": self.batch_size,
            "log_level": self.log_level,
        }
    
    def validate(self) -> bool:
        """Validate configuration"""
        # Check if at least SMTP credentials are provided
        if not self.smtp_user or not self.smtp_password:
            logger.warning(
                "SMTP credentials not configured. Email notifications will be skipped. "
                "Set SMTP_USER and SMTP_PASSWORD environment variables."
            )
            return False
        
        logger.info("Alert Notification Service configuration validated")
        return True
    
    def __repr__(self) -> str:
        """String representation (excluding sensitive info)"""
        return (
            f"AlertNotificationConfig("
            f"smtp_server={self.smtp_server}, "
            f"from_email={self.from_email}, "
            f"webhook_configured={bool(self.webhook_url)}, "
            f"slack_configured={bool(self.slack_webhook)}, "
            f"enabled={self.enabled})"
        )


# Global configuration instance
_alert_config: Optional[AlertNotificationConfig] = None


def get_alert_config() -> AlertNotificationConfig:
    """Get or create global alert configuration"""
    global _alert_config
    if _alert_config is None:
        _alert_config = AlertNotificationConfig()
        _alert_config.validate()
    return _alert_config


def load_alert_config() -> Dict:
    """Load and return alert configuration as dictionary"""
    config = get_alert_config()
    return config.to_dict()
