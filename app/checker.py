from __future__ import annotations

import socket
import ssl
import time
from datetime import datetime, timezone
from urllib.parse import urlparse

import httpx
from sqlalchemy.orm import Session

from app.models import Check, Monitor


def _tls_expiry(url: str, timeout: int) -> datetime | None:
    """Return the TLS certificate expiry for an https URL, else None."""
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname:
        return None
    port = parsed.port or 443
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((parsed.hostname, port), timeout=timeout) as sock:
            with ctx.wrap_socket(sock, server_hostname=parsed.hostname) as tls:
                cert = tls.getpeercert()
                not_after = cert.get("notAfter") if cert else None
                if not not_after:
                    return None
                return datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z").replace(
                    tzinfo=timezone.utc
                )
    except Exception:
        return None


def run_check(monitor: Monitor) -> Check:
    """Perform one HTTP check and return an unsaved Check row."""
    start = time.perf_counter()
    status_code: int | None = None
    error: str | None = None
    is_up = False

    try:
        with httpx.Client(timeout=monitor.timeout_seconds, follow_redirects=True) as client:
            resp = client.get(monitor.url)
            status_code = resp.status_code
            is_up = resp.status_code == monitor.expected_status
            if not is_up:
                error = f"expected {monitor.expected_status}, got {resp.status_code}"
    except httpx.TimeoutException:
        error = "timeout"
    except httpx.RequestError as exc:
        error = f"request error: {exc.__class__.__name__}"
    except Exception as exc:  # noqa: BLE001
        error = f"unexpected error: {exc.__class__.__name__}"

    elapsed_ms = int((time.perf_counter() - start) * 1000)

    return Check(
        monitor_id=monitor.id,
        checked_at=datetime.now(timezone.utc),
        status_code=status_code,
        response_ms=elapsed_ms,
        is_up=is_up,
        error=error,
        tls_expires_at=_tls_expiry(monitor.url, monitor.timeout_seconds),
    )


def check_and_store(db: Session, monitor: Monitor) -> Check:
    """Run a check for one monitor and persist it."""
    check = run_check(monitor)
    db.add(check)
    db.commit()
    db.refresh(check)
    return check

    process_state_change(db, monitor, check.is_up)
    return check