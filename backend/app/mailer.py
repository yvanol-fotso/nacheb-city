import json
import logging
import smtplib
import ssl
import urllib.request
from email.message import EmailMessage

from .config import settings

log = logging.getLogger("nacheb.mail")


def provider() -> str:
    p = settings.mail_provider
    if p == "auto":
        return "resend" if settings.resend_api_key else "smtp" if settings.smtp_host else "log"
    return p


def _resend(to: str, subject: str, body: str) -> None:
    req = urllib.request.Request(
        "https://api.resend.com/emails",
        data=json.dumps({"from": settings.mail_from, "to": [to], "subject": subject, "text": body}).encode(),
        headers={"Authorization": f"Bearer {settings.resend_api_key}", "Content-Type": "application/json", "User-Agent": "nacheb-city/0.1"},
    )
    urllib.request.urlopen(req, timeout=15).read()


def _smtp(to: str, subject: str, body: str) -> None:
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = settings.mail_from, to, subject
    msg.set_content(body)
    if settings.smtp_security == "ssl":
        server = smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=15, context=ssl.create_default_context())
    else:
        server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15)
        if settings.smtp_security == "starttls":
            server.starttls(context=ssl.create_default_context())
    with server:
        if settings.smtp_user:
            server.login(settings.smtp_user, settings.smtp_password)
        server.send_message(msg)


def send_mail(to: str, subject: str, body: str) -> bool:
    p = provider()
    configured = (p == "resend" and settings.resend_api_key) or (p == "smtp" and settings.smtp_host)
    if configured:
        try:
            (_resend if p == "resend" else _smtp)(to, subject, body)
            return True
        except Exception:
            log.exception("Échec d'envoi (%s) à %s", p, to)
            return False
    log.warning("Aucun fournisseur d'email configuré (MAIL_PROVIDER=%s). Email NON envoyé à %s\n--- %s ---\n%s", p, to, subject, body)
    return False
