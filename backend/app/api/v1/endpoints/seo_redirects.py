"""
Admin-managed URL redirects API (/api/v1/seo-redirects).
"""

from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.auth import get_current_admin_user
from app.core.deps import get_db
from app.db.models.seo_page import SeoRedirect
from app.db.models.user import User
from app.models.seo_page import SeoRedirectCreate, SeoRedirectResponse, SeoRedirectUpdate
from app.services.seo_page_slug import normalize_redirect_source

router = APIRouter()


def _normalize_target(raw: str) -> str:
    val = (raw or "").strip()
    if val.startswith(("http://", "https://")):
        return val
    if not val.startswith("/"):
        val = f"/{val}"
    return val


@router.get("/active", response_model=List[SeoRedirectResponse])
def list_active_redirects(db: Session = Depends(get_db)):
    """Public list of active redirects consumed by the Astro storefront middleware."""
    return (
        db.query(SeoRedirect)
        .filter(SeoRedirect.is_active.is_(True))
        .order_by(SeoRedirect.id.asc())
        .all()
    )


@router.get("", response_model=List[SeoRedirectResponse])
def list_all_redirects(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    return db.query(SeoRedirect).order_by(SeoRedirect.updated_at.desc(), SeoRedirect.id.desc()).all()


@router.post("", response_model=SeoRedirectResponse, status_code=status.HTTP_201_CREATED)
def create_redirect(
    body: SeoRedirectCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    source = normalize_redirect_source(body.source_path)
    target = _normalize_target(body.target_url)
    if source == "/":
        raise HTTPException(status_code=422, detail="Cannot redirect the homepage '/'.")
    if target.rstrip("/").lower() == source:
        raise HTTPException(status_code=422, detail="Redirect source and target cannot be identical.")
    if db.query(SeoRedirect.id).filter(SeoRedirect.source_path == source).first() is not None:
        raise HTTPException(status_code=409, detail=f"A redirect for '{source}' already exists.")

    row = SeoRedirect(
        source_path=source,
        target_url=target,
        status_code=body.status_code,
        is_active=body.is_active,
        notes=body.notes,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.put("/{redirect_id}", response_model=SeoRedirectResponse)
def update_redirect(
    redirect_id: int,
    body: SeoRedirectUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    row = db.query(SeoRedirect).filter(SeoRedirect.id == redirect_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Redirect not found")

    updates = body.model_dump(exclude_unset=True)
    if "source_path" in updates and updates["source_path"] is not None:
        source = normalize_redirect_source(updates["source_path"])
        if source == "/":
            raise HTTPException(status_code=422, detail="Cannot redirect the homepage '/'.")
        conflict = (
            db.query(SeoRedirect.id)
            .filter(SeoRedirect.source_path == source, SeoRedirect.id != redirect_id)
            .first()
        )
        if conflict is not None:
            raise HTTPException(status_code=409, detail=f"A redirect for '{source}' already exists.")
        updates["source_path"] = source

    if "target_url" in updates and updates["target_url"] is not None:
        updates["target_url"] = _normalize_target(updates["target_url"])

    final_source = updates.get("source_path", row.source_path)
    final_target = updates.get("target_url", row.target_url)
    if final_target.rstrip("/").lower() == final_source:
        raise HTTPException(status_code=422, detail="Redirect source and target cannot be identical.")

    for k, v in updates.items():
        setattr(row, k, v)
    db.commit()
    db.refresh(row)
    return row


@router.delete("/{redirect_id}")
def delete_redirect(
    redirect_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    row = db.query(SeoRedirect).filter(SeoRedirect.id == redirect_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Redirect not found")
    db.delete(row)
    db.commit()
    return {"message": "Redirect deleted"}
