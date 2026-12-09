import smtplib, logging
from email.message import EmailMessage
from .config import settings
log = logging.getLogger("proofpath.mail")

def send_mail(to: str, subject: str, body: str):
    if not settings.SMTP_HOST:
        log.warning("SMTP not configured. EMAIL to=%s subject=%s\n%s", to, subject, body)  # dev fallback
        return
    msg = EmailMessage(); msg["To"] = to; msg["From"] = settings.SMTP_FROM; msg["Subject"] = subject; msg.set_content(body)
    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as s:
            s.starttls()
            if settings.SMTP_USER: s.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            s.send_message(msg)
    except Exception as e:
        log.error("Mail send failed: %s", e)
