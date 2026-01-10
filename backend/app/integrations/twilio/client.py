"""
Twilio client for WhatsApp notifications
"""
import logging
from typing import Optional
from twilio.rest import Client
from twilio.base.exceptions import TwilioException

from app.config import settings

logger = logging.getLogger(__name__)


class TwilioClient:
    """Client for sending WhatsApp notifications via Twilio"""

    def __init__(self):
        self.client = None
        self.from_number = None
        self.to_number = None
        self._initialize_client()

    def _initialize_client(self):
        """Initialize Twilio client"""
        try:
            if not all([
                settings.twilio_account_sid,
                settings.twilio_auth_token,
                settings.twilio_whatsapp_number,
                settings.whatsapp_recipient_number
            ]):
                logger.warning("Twilio credentials not fully configured")
                return

            self.client = Client(
                settings.twilio_account_sid,
                settings.twilio_auth_token
            )
            self.from_number = f"whatsapp:{settings.twilio_whatsapp_number}"
            self.to_number = f"whatsapp:{settings.whatsapp_recipient_number}"

            logger.info("Twilio client initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize Twilio client: {e}")

    def send_notification(self, message: str, notification_type: Optional[str] = None) -> bool:
        """Send WhatsApp notification"""
        if not self.client or not self.from_number or not self.to_number:
            logger.error("Twilio client not properly initialized")
            return False

        try:
            # Add emoji based on notification type
            emoji_map = {
                "conflict": "🚨",
                "uncertainty": "⚠️",
                "refusal": "❌",
                "success": "✅",
                "info": "ℹ️"
            }

            emoji = emoji_map.get(notification_type or "info", "📢")
            full_message = f"{emoji} Multimodal RAG Alert\n\n{message}"

            # Send message
            message_obj = self.client.messages.create(
                body=full_message,
                from_=self.from_number,
                to=self.to_number
            )

            logger.info(f"WhatsApp notification sent: {message_obj.sid}")
            return True

        except TwilioException as e:
            logger.error(f"Twilio error sending notification: {e}")
            return False
        except Exception as e:
            logger.error(f"Failed to send notification: {e}")
            return False

    def send_status_update(self, status: str, details: Optional[str] = None) -> bool:
        """Send system status update"""
        message = f"System Status: {status}"
        if details:
            message += f"\n\n{details}"

        return self.send_notification(message, "info")

    def test_connection(self) -> bool:
        """Test Twilio connection"""
        if not self.client:
            return False

        try:
            # Try to get account info
            account = self.client.api.accounts(settings.twilio_account_sid).fetch()
            logger.info(f"Twilio connection test successful: {account.friendly_name}")
            return True
        except Exception as e:
            logger.error(f"Twilio connection test failed: {e}")
            return False
