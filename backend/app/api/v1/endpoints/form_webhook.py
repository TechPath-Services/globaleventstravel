"""Admin-only form webhook settings, test send, and recent deliveries."""

from typing import Optional
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth import get_current_admin_user
from app.core.deps import get_db
from app.crud import site_settings as site_settings_crud
from app.db.models.site_settings import SiteSettings
from app.db.models.user import User
from app.services.form_webhook.delivery import list_deliveries, send_test

router = APIRouter()

_LOOPBACK = {"localhost", "127.0.0.1", "::1"}


class FormWebhookUpdate(BaseModel):
    url: Optional[str] = None
    enabled: Optional[bool] = None
    secret: Optional[str] = Field(None, max_length=500)


class FormWebhookView(BaseModel):
    url: Optional[str] = None
    enabled: bool = False
    secret_configured: bool = False


class FormWebhookTestResult(BaseModel):
    ok: bool
    status_code: Optional[int] = None
    error: Optional[str] = None
    idempotency_key: str


def validate_webhook_url(url: str) -> str:
    """https required. http is accepted only for a loopback host so a local mock can be tested."""
    text = url.strip()
    if not text:
        raise ValueError("Webhook URL is empty")
    if len(text) > 2000:
        raise ValueError("Webhook URL is too long")
    parsed = urlparse(text)
    if parsed.username or parsed.password:
        raise ValueError("Webhook URL must not include a username or password")
    host = (parsed.hostname or "").lower()
    if parsed.scheme == "https" and host:
        return text
    if parsed.scheme == "http" and host in _LOOPBACK:
        return text
    raise ValueError("Webhook URL must start with https://. http:// is only allowed for localhost.")


def _view(row: Optional[SiteSettings]) -> FormWebhookView:
    if row is None:
        return FormWebhookView()
    return FormWebhookView(
        url=row.form_webhook_url,
        enabled=bool(row.form_webhook_enabled),
        secret_configured=bool(row.form_webhook_secret),
    )


def _ensure_row(db: Session) -> SiteSettings:
    row = site_settings_crud.get(db)
    if row is not None:
        return row
    return SiteSettings(
        id=site_settings_crud.SITE_SETTINGS_ID,
        company_name="Global Events Travels",
        email="info@globaleventstravels.com",
        phone="+91 63833 13359",
        form_webhook_enabled=False,
    )


@router.get("", response_model=FormWebhookView)
def read_form_webhook(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    """Current URL and whether a secret is stored. The secret itself is never returned."""
    return _view(site_settings_crud.get(db))


@router.put("", response_model=FormWebhookView)
def update_form_webhook(
    body: FormWebhookUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    """Update URL, enabled flag, and optional secret. Omit secret to keep the saved value."""
    data = body.model_dump(exclude_unset=True)
    row = _ensure_row(db)
    if "url" in data:
        raw = data["url"]
        if raw is None or not str(raw).strip():
            row.form_webhook_url = None
        else:
            try:
                row.form_webhook_url = validate_webhook_url(str(raw))
            except ValueError as exc:
                raise HTTPException(status_code=422, detail=str(exc)) from exc
    if "enabled" in data and data["enabled"] is not None:
        row.form_webhook_enabled = bool(data["enabled"])
    if "secret" in data:
        secret = data["secret"]
        if secret is None or not str(secret).strip():
            row.form_webhook_secret = None
        else:
            row.form_webhook_secret = str(secret).strip()
    if row.form_webhook_enabled and not row.form_webhook_url:
        raise HTTPException(
            status_code=422,
            detail="Add an https URL before turning forwarding on",
        )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _view(row)


@router.post("/test", response_model=FormWebhookTestResult)
def test_form_webhook(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    """POST a sample payload with event_type test. Does not use a visitor submission."""
    try:
        result = send_test(db)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return result


@router.get("/deliveries")
def recent_deliveries(
    limit: int = Query(20, ge=1, le=50),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    """Last delivery attempts. Phone numbers and the secret are not included."""
    return list_deliveries(db, limit=limit)
