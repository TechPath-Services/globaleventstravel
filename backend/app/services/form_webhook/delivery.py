"""Outbox insert and HTTP delivery. The visitor request never waits on the remote URL."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta
from typing import Optional

import httpx
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.crud import site_settings as site_settings_crud
from app.db.models.form_webhook import FormWebhookDelivery
from app.db.session import SessionLocal

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 4
# Delay after attempt 1, 2, and 3. The first attempt is immediate.
RETRY_AFTER_ATTEMPT = {1: 60, 2: 300, 3: 1800}
CONNECT_TIMEOUT = 3.0
READ_TIMEOUT = 8.0
USER_AGENT = "GlobalEventsTravels-FormWebhook/1.0"


def _timeout() -> httpx.Timeout:
    return httpx.Timeout(READ_TIMEOUT, connect=CONNECT_TIMEOUT)


def webhook_config(db: Session) -> tuple[Optional[str], bool, Optional[str]]:
    row = site_settings_crud.get(db)
    if row is None:
        return None, False, None
    url = (row.form_webhook_url or "").strip() or None
    return url, bool(row.form_webhook_enabled), row.form_webhook_secret or None


def enqueue(db: Session, payload: dict) -> bool:
    """Insert one outbox row. False when forwarding is off or this key already exists."""
    url, enabled, _secret = webhook_config(db)
    if not enabled or not url:
        return False
    key = str(payload.get("idempotency_key") or "")
    if not key:
        return False
    row = FormWebhookDelivery(
        idempotency_key=key[:80],
        form_id=str(payload.get("form_id") or "")[:50],
        event_type=str(payload.get("event_type") or "form_submission")[:32],
        payload_json=json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        status="pending",
        attempts=0,
        next_attempt_at=datetime.utcnow(),
    )
    try:
        db.add(row)
        db.commit()
        return True
    except IntegrityError:
        db.rollback()
        return False
    except Exception:
        db.rollback()
        raise


def queue_submission(db: Session, background_tasks, payload: dict) -> None:
    """Enqueue after the form row is committed. Swallow errors so the 201 still returns."""
    try:
        queued = enqueue(db, payload)
    except Exception as exc:
        logger.warning("form webhook enqueue failed: %s", type(exc).__name__)
        return
    if queued and background_tasks is not None:
        background_tasks.add_task(deliver_outbox_once)


def deliver_outbox_once() -> None:
    """One pass over due rows. Used by the request background task and the poller."""
    db = SessionLocal()
    try:
        process_due_deliveries(db)
    except Exception as exc:
        logger.warning("form webhook delivery pass failed: %s", type(exc).__name__)
    finally:
        db.close()


def process_due_deliveries(
    db: Session,
    *,
    client: Optional[httpx.Client] = None,
    now: Optional[datetime] = None,
    limit: int = 20,
) -> int:
    moment = now or datetime.utcnow()
    _requeue_stuck(db, moment)
    url, enabled, secret = webhook_config(db)
    if not enabled or not url:
        return 0
    rows = (
        db.query(FormWebhookDelivery)
        .filter(
            FormWebhookDelivery.status == "pending",
            FormWebhookDelivery.next_attempt_at <= moment,
        )
        .order_by(FormWebhookDelivery.id.asc())
        .limit(limit)
        .all()
    )
    owns_client = client is None
    http = client or httpx.Client(timeout=_timeout())
    handled = 0
    try:
        for row in rows:
            if not _claim(db, row.id, moment):
                continue
            _finish(db, row.id, url, secret, http, moment)
            handled += 1
    finally:
        if owns_client:
            http.close()
    return handled


def _claim(db: Session, delivery_id: int, moment: datetime) -> bool:
    result = db.execute(
        update(FormWebhookDelivery)
        .where(
            FormWebhookDelivery.id == delivery_id,
            FormWebhookDelivery.status == "pending",
        )
        .values(status="sending", attempts=FormWebhookDelivery.attempts + 1, updated_at=moment)
    )
    db.commit()
    return result.rowcount == 1


def _finish(
    db: Session,
    delivery_id: int,
    url: str,
    secret: Optional[str],
    client: httpx.Client,
    moment: datetime,
) -> None:
    row = db.query(FormWebhookDelivery).filter(FormWebhookDelivery.id == delivery_id).one()
    outcome, code, error = _post(client, url, secret, row)
    row.last_status_code = code
    row.last_error = error
    row.updated_at = moment
    if outcome == "ok":
        row.status = "delivered"
    elif outcome == "retry" and row.attempts < MAX_ATTEMPTS:
        delay = RETRY_AFTER_ATTEMPT.get(row.attempts, 1800)
        row.status = "pending"
        row.next_attempt_at = moment + timedelta(seconds=delay)
    else:
        row.status = "failed"
    db.add(row)
    db.commit()
    logger.info(
        "form webhook %s id=%s form_id=%s attempts=%s http=%s",
        row.status,
        row.id,
        row.form_id,
        row.attempts,
        code,
    )


def _post(
    client: httpx.Client,
    url: str,
    secret: Optional[str],
    row: FormWebhookDelivery,
) -> tuple[str, Optional[int], Optional[str]]:
    headers = {
        "Content-Type": "application/json",
        "Idempotency-Key": row.idempotency_key,
        "User-Agent": USER_AGENT,
    }
    if secret:
        headers["X-Webhook-Secret"] = secret
    body = row.payload_json.encode("utf-8")
    try:
        response = client.post(url, content=body, headers=headers)
    except httpx.TimeoutException:
        return "retry", None, "timeout"
    except httpx.RequestError:
        return "retry", None, "connection_error"
    code = response.status_code
    if 200 <= code < 300:
        return "ok", code, None
    if code in (408, 429) or 500 <= code <= 599:
        return "retry", code, f"HTTP {code}"
    return "fail", code, f"HTTP {code}"


def _requeue_stuck(db: Session, moment: datetime) -> None:
    cutoff = moment - timedelta(minutes=2)
    db.execute(
        update(FormWebhookDelivery)
        .where(
            FormWebhookDelivery.status == "sending",
            FormWebhookDelivery.updated_at < cutoff,
            FormWebhookDelivery.attempts < MAX_ATTEMPTS,
        )
        .values(status="pending", next_attempt_at=moment, updated_at=moment)
    )
    db.execute(
        update(FormWebhookDelivery)
        .where(
            FormWebhookDelivery.status == "sending",
            FormWebhookDelivery.updated_at < cutoff,
            FormWebhookDelivery.attempts >= MAX_ATTEMPTS,
        )
        .values(status="failed", last_error="interrupted", updated_at=moment)
    )
    db.commit()


def send_test(db: Session) -> dict:
    """POST one sample payload immediately. Allowed even when forwarding is disabled."""
    from app.services.form_webhook.payload import build_test_payload

    url, _enabled, secret = webhook_config(db)
    if not url:
        raise ValueError("Save a webhook URL first")
    payload = build_test_payload()
    row = FormWebhookDelivery(
        idempotency_key=payload["idempotency_key"][:80],
        form_id="webhook_test",
        event_type="test",
        payload_json=json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        status="sending",
        attempts=1,
        next_attempt_at=datetime.utcnow(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    moment = datetime.utcnow()
    with httpx.Client(timeout=_timeout()) as client:
        outcome, code, error = _post(client, url, secret, row)
    if outcome == "ok":
        row.status = "delivered"
    elif outcome == "retry":
        row.status = "pending"
        row.next_attempt_at = moment + timedelta(seconds=RETRY_AFTER_ATTEMPT[1])
    else:
        row.status = "failed"
    row.last_status_code = code
    row.last_error = error
    row.updated_at = moment
    db.add(row)
    db.commit()
    logger.info("form webhook test id=%s http=%s status=%s", row.id, code, row.status)
    return {
        "ok": outcome == "ok",
        "status_code": code,
        "error": error,
        "idempotency_key": row.idempotency_key,
    }


def list_deliveries(db: Session, limit: int = 20) -> list[dict]:
    """Recent attempts for the admin screen. The payload (and any phone) is not returned."""
    rows = db.query(FormWebhookDelivery).order_by(FormWebhookDelivery.id.desc()).limit(limit).all()
    return [
        {
            "id": row.id,
            "form_id": row.form_id,
            "event_type": row.event_type,
            "status": row.status,
            "attempts": row.attempts,
            "last_status_code": row.last_status_code,
            "last_error": row.last_error,
            "created_at": row.created_at.isoformat() + "Z" if row.created_at else None,
            "next_attempt_at": (
                row.next_attempt_at.isoformat() + "Z" if row.next_attempt_at else None
            ),
        }
        for row in rows
    ]
