import smtplib
from email.message import EmailMessage

from app.core.config import settings
from app.core.logging import logger


def send_email(to: str, subject: str, body: str) -> None:
    if settings.ENVIRONMENT == "development":
        logger.info(f"[DEV EMAIL] To: {to} | Subject: {subject}\n{body}")
        return

    message = EmailMessage()
    message["From"] = settings.EMAIL_FROM
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
        server.starttls()
        server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        server.send_message(message)


def send_password_reset_email(to: str, reset_token: str) -> None:
    reset_link = f"{settings.FRONTEND_URL}/reset-password?token={reset_token}"
    subject = "Reset your Ahadu Bank Fraud Detection password"
    body = (
        f"We received a request to reset your password.\n\n"
        f"Click the link below to choose a new password. This link expires in 15 minutes.\n\n"
        f"{reset_link}\n\n"
        f"If you did not request this, you can safely ignore this email."
    )
    send_email(to, subject, body)