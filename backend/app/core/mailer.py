import smtplib, logging
from email.message import EmailMessage
from .config import settings
log = logging.getLogger("proofpath.mail")

def send_mail(to: str, subject: str, body: str) -> bool:
    """Returns True only if the message was handed to an SMTP server."""
    if not settings.SMTP_HOST:
        log.warning("SMTP not configured. EMAIL to=%s subject=%s\n%s", to, subject, body)  # dev fallback
        return False
    msg = EmailMessage(); msg["To"] = to; msg["From"] = settings.SMTP_FROM; msg["Subject"] = subject; msg.set_content(body)
    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as s:
            s.starttls()
            if settings.SMTP_USER: s.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            s.send_message(msg)
        return True
    except Exception as e:
        log.error("Mail send failed: %s", e)
        return False
