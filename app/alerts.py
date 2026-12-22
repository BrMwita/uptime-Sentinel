import logging

from sqlalchemy.orm import Session

from app.models import Monitor, utcnow

logger = logging.getLogger("uptime_sentinel.alerts")


def _send(subject: str, body: str) -> None:
    """Stub sender. Later: SMTP / webhook / Slack."""
    logger.warning("ALERT | %s | %s", subject, body)


def process_state_change(db: Session, monitor: Monitor, is_up: bool) -> None:
    """Compare new state to last_status; alert only on transitions."""
    new_state = "up" if is_up else "down"
    old_state = monitor.last_status

    if old_state == new_state:
        return  # no change -> no alert (this is the dedupe)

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