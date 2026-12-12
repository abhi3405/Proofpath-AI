import smtplib, logging, httpx
from email.message import EmailMessage
from .config import settings
log = logging.getLogger("proofpath.mail")

def send_mail(to: str, subject: str, body: str) -> bool:
    """Returns True only if the message was handed to an SMTP server."""
    if settings.BREVO_API_KEY:       # HTTPS API (port 443): works on hosts that block SMTP ports, e.g. Render free
        try:
            r = httpx.post("https://api.brevo.com/v3/smtp/email", timeout=15, headers={"api-key": settings.BREVO_API_KEY, "accept": "application/json"},
                           json={"sender": {"name": settings.APP_NAME, "email": settings.SMTP_FROM}, "to": [{"email": to}], "subject": subject, "textContent": body})
            if r.status_code < 300: return True
            log.error("Brevo send failed: HTTP %s %s", r.status_code, r.text[:200]); return False
        except httpx.HTTPError as e:
            log.error("Brevo send failed: %s", e); return False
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
