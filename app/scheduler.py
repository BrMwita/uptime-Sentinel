from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy import select

from app.checker import check_and_store
from app.db import SessionLocal
from app.models import Monitor

scheduler = BackgroundScheduler(timezone="UTC")


def check_all_enabled() -> None:
    db = SessionLocal()
    try:
        monitors = db.scalars(select(Monitor).where(Monitor.enabled.is_(True))).all()
        for monitor in monitors:
            try:
                check_and_store(db, monitor)
            except Exception:
                # One bad monitor shouldn't stop the rest.
                continue
    finally:
        db.close()


def start_scheduler() -> None:
    if scheduler.running:
        return
    scheduler.add_job(
        check_all_enabled,
        trigger="interval",
        seconds=30,
        id="check_all_enabled",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)