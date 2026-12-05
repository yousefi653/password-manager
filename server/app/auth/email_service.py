import smtplib
import ssl
from email.message import EmailMessage

from pydantic import BaseModel, EmailStr

from server.app.core.config import settings
from server.logger import get_logger

logger = get_logger(__name__)


class Email(BaseModel):
    email: EmailStr


def send_verification_email(recipient: Email, verification_code: str) -> bool:

    msg = EmailMessage()
    msg.set_content(f"Your verification code is: {verification_code}")

    msg["Subject"] = "Verification Code"
    msg["From"] = settings.EMAIL_HOST_USER
    msg["To"] = str(recipient.email)

    logger.info(
        "Sending verification email to %s via %s:%s",
        recipient.email,
        settings.EMAIL_HOST,
        settings.EMAIL_HOST_PORT,
    )

    try:
        with smtplib.SMTP(
            host=settings.EMAIL_HOST, port=settings.EMAIL_HOST_PORT, timeout=20
        ) as smtp:
            smtp.ehlo()
            smtp.starttls(context=ssl.create_default_context())
            smtp.login(
                user=settings.EMAIL_HOST_USER, password=settings.EMAIL_HOST_PASSWORD.get_secret_value()
            )
            smtp.send_message(msg=msg)

        return True

    except (smtplib.SMTPException, OSError):
        logger.exception("Failed to send verification email to %s", recipient.email)
        return False
