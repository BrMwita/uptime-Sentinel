import logging
import smtplib
from email.message import EmailMessage

import httpx
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Monitor, utcnow

logger = logging.getLogger("uptime_sentinel.alerts")


def _send_webhook(subject: str, body: str) -> None:
    if not settings.alert_webhook_url:
        return
    try:
        httpx.post(
            settings.alert_webhook_url,
            json={"text": f"{subject}\n{body}"},
            timeout=5,
        )
    except Exception as exc:  # noqa: BLE001
        logger.error("webhook alert failed: %s", exc)


def _send_email(subject: str, body: str) -> None:
    if not (settings.smtp_host and settings.smtp_from and settings.alert_email_to):
        return
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.smtp_from
    msg["To"] = settings.alert_email_to
    msg.set_content(body)
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
            smtp.starttls()
            if settings.smtp_username and settings.smtp_password:
                smtp.login(settings.smtp_username, settings.smtp_password)
            smtp.send_message(msg)
    except Exception as exc:  # noqa: BLE001
        logger.error("email alert failed: %s", exc)


def _send(subject: str, body: str) -> None:
    logger.warning("ALERT | %s | %s", subject, body)
    _send_webhook(subject, body)
    _send_email(subject, body)


def process_state_change(db: Session, monitor: Monitor, is_up: bool) -> None:
    new_state = "up" if is_up else "down"
    old_state = monitor.last_status

    if old_state == new_state:
        return  # dedupe

    if new_state == "down":
        _send(
            subject=f"DOWN: {monitor.name}",
            body=f"{monitor.url} is down (check failed).",
        )
    elif new_state == "up" and old_state == "down":
        _send(
            subject=f"RECOVERED: {monitor.name}",
            body=f"{monitor.url} is back up.",
        )

    monitor.last_status = new_state
    monitor.last_alert_at = utcnow()
    db.commit()