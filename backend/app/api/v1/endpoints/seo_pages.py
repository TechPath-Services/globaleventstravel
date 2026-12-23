"""
Dynamic SEO Pages API endpoints (public + admin).
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from secrets import token_urlsafe
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.auth import get_current_admin_user
from app.core.deps import get_db
from app.core.reserved_slugs import RESERVED_SEO_PAGE_SLUGS
from app.db.models.seo_page import SeoPage, SeoPagePreview, SeoPageRevision
from app.db.models.user import User
from app.models.common import PaginatedResponse
from app.models.seo_page import (
    MarkdownImportPreviewResponse,
    MarkdownImportRequest,
    PreviewSessionRequest,
    PreviewSessionResponse,
    ResolvedTrek,
    ResolveTreksPreviewRequest,
    SeoPageCreate,
    SeoPageListItem,
    SeoPagePublicResponse,
    SeoPageResponse,
    SeoPageRevisionResponse,
    SeoPageUpdate,
    SeoReportResponse,
    SlugCheckRequest,
    SlugCheckResponse,
)
from app.services.seo_page_import import MarkdownImportError, parse_markdown_seo_page
from app.services.seo_page_render import sanitize_html
from app.services.seo_page_resolver import resolve_treks_for_page
from app.services.seo_page_seo import score_seo_page
from app.services.seo_page_slug import normalize_slug, slug_block_reason

router = APIRouter()

_PREVIEW_TTL = timedelta(hours=2)

_SNAPSHOT_FIELDS = (
    "slug",
    "page_type",
    "title",
    "h1",
    "subtitle",
    "hero_image",
    "hero_image_alt",
    "answer_summary",
    "intro_html",
    "body_html",
    "howto",
    "trek_filter",
    "pinned_trek_ids",
    "excluded_trek_ids",
    "min_treks",
    "faqs",
    "related_links",
    "departure_city_id",
    "meta_title",
    "meta_description",
    "focus_keyword",
    "canonical_url",
    "og_image",
    "noindex",
    "schema_type",
    "status",
    "published_at",
    "last_reviewed_at",
    "notes",
)


def _jsonable(val: Any) -> Any:
    if isinstance(val, datetime):
        return val.isoformat()
    if isinstance(val, dict):
        return {k: _jsonable(v) for k, v in val.items()}
    if isinstance(val, list):
        return [_jsonable(x) for x in val]
    return val


def _page_snapshot(page: SeoPage) -> Dict[str, Any]:
    return {field: _jsonable(getattr(page, field)) for field in _SNAPSHOT_FIELDS}


def _safe_author_id(current_admin: Optional[User]) -> Optional[int]:
    """Firebase-authenticated admins have synthetic id=0 (not in users table)."""
    if current_admin and current_admin.id and current_admin.id > 0:
        return current_admin.id
    return None


def _record_revision(db: Session, page: SeoPage, author_id: Optional[int]) -> None:
    rev = SeoPageRevision(
        page_id=page.id,
        author_id=author_id,
        snapshot=json.dumps(_page_snapshot(page)),
    )
    db.add(rev)


def _is_live(page: SeoPage) -> bool:
    if page.status != "published":
        return False
    if page.published_at is not None:
        pub = page.published_at.replace(tzinfo=None) if page.published_at.tzinfo else page.published_at
        if pub > datetime.utcnow():
            return False
    return True


def _effective_noindex(page_type: str, noindex: bool, min_treks: int, trek_count: int) -> bool:
    if noindex:
        return True
    if page_type != "custom" and trek_count < min_treks:
        return True
    return False


def _compute_score(db: Session, data: Dict[str, Any]) -> tuple[SeoReportResponse, List[ResolvedTrek]]:
    treks = resolve_treks_for_page(
        db,
        trek_filter=data.get("trek_filter"),
        pinned_trek_ids=data.get("pinned_trek_ids"),
        excluded_trek_ids=data.get("excluded_trek_ids"),
    )
    report = score_seo_page(data, matching_treks_count=len(treks))
    return report, treks


def _to_public_response(db: Session, page: SeoPage) -> SeoPagePublicResponse:
    treks = resolve_treks_for_page(
        db,
        trek_filter=page.trek_filter,
        pinned_trek_ids=page.pinned_trek_ids,
        excluded_trek_ids=page.excluded_trek_ids,
    )
    eff_noindex = _effective_noindex(page.page_type, bool(page.noindex), page.min_treks, len(treks))
    base = SeoPageResponse.model_validate(page).model_dump()
    return SeoPagePublicResponse(**base, resolved_treks=treks, effective_noindex=eff_noindex)


# ---------------------------------------------------------------------------
# Static utility & admin sub-routes (MUST come before /{slug})
# ---------------------------------------------------------------------------


@router.get("/reserved-slugs")
def get_reserved_slugs() -> Dict[str, List[str]]:
    return {"slugs": sorted(RESERVED_SEO_PAGE_SLUGS)}


@router.post("/check-slug", response_model=SlugCheckResponse)
def check_slug_availability(
    body: SlugCheckRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    norm = normalize_slug(body.slug)
    reason = slug_block_reason(db, norm, exclude_page_id=body.exclude_page_id)
    return SlugCheckResponse(slug=norm, available=reason is None, reason=reason)


@router.post("/resolve-treks", response_model=List[ResolvedTrek])
def preview_resolved_treks(
    body: ResolveTreksPreviewRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    return resolve_treks_for_page(
        db,
        trek_filter=body.trek_filter.model_dump() if body.trek_filter else None,
        pinned_trek_ids=body.pinned_trek_ids,
        excluded_trek_ids=body.excluded_trek_ids,
    )


@router.post("/import-markdown/preview", response_model=MarkdownImportPreviewResponse)
def preview_markdown_import(
    body: MarkdownImportRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    try:
        parsed = parse_markdown_seo_page(body.markdown)
    except MarkdownImportError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    fields = parsed["fields"]
    reason = slug_block_reason(db, fields.get("slug") or "")
    report, _ = _compute_score(db, fields)
    return MarkdownImportPreviewResponse(
        fields=fields,
        warnings=parsed["warnings"],
        errors=parsed["errors"],
        slug_available=reason is None,
        slug_conflict_reason=reason,
        seo=report,
    )


@router.post("/import-markdown", response_model=SeoPageResponse, status_code=status.HTTP_201_CREATED)
def import_markdown_page(
    body: MarkdownImportRequest,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    try:
        parsed = parse_markdown_seo_page(body.markdown)
    except MarkdownImportError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if parsed["errors"]:
        raise HTTPException(status_code=422, detail="; ".join(parsed["errors"]))

    fields = dict(parsed["fields"])
    fields["status"] = "draft"  # Always import as draft
    slug = fields["slug"]

    existing = db.query(SeoPage).filter(SeoPage.slug == slug).first()
    if existing and not body.overwrite:
        raise HTTPException(
            status_code=409,
            detail=f"An SEO page with slug '{slug}' already exists. Enable overwrite to update it.",
        )

    reason = slug_block_reason(db, slug, exclude_page_id=existing.id if existing else None)
    if reason:
        raise HTTPException(status_code=422, detail=reason)

    validated = SeoPageCreate.model_validate(fields)
    payload = validated.model_dump()
    payload["intro_html"] = sanitize_html(payload.get("intro_html"))
    payload["body_html"] = sanitize_html(payload.get("body_html"))
    report, _ = _compute_score(db, payload)
    payload["seo_score"] = report.score

    author_id = _safe_author_id(current_admin)
    if existing:
        for k, v in payload.items():
            setattr(existing, k, v)
        existing.status = "draft"
        db.flush()
        _record_revision(db, existing, author_id)
        db.commit()
        db.refresh(existing)
        return existing

    page = SeoPage(**payload, author_id=author_id)
    db.add(page)
    db.flush()
    _record_revision(db, page, author_id)
    db.commit()
    db.refresh(page)
    return page


@router.post("/preview", response_model=PreviewSessionResponse)
def create_preview_session(
    body: PreviewSessionRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    now = datetime.utcnow()
    db.query(SeoPagePreview).filter(SeoPagePreview.expires_at < now).delete()

    data = body.model_dump()
    token = data.pop("token", None)
    data["intro_html"] = sanitize_html(data.get("intro_html"))
    data["body_html"] = sanitize_html(data.get("body_html"))

    report, treks = _compute_score(db, data)
    eff_noindex = _effective_noindex(
        data.get("page_type") or "collection",
        bool(data.get("noindex")),
        int(data.get("min_treks") if data.get("min_treks") is not None else 3),
        len(treks),
    )

    payload: Dict[str, Any] = {k: _jsonable(v) for k, v in data.items()}
    payload["id"] = 0
    payload["seo_score"] = report.score
    payload["author_id"] = None
    payload["created_at"] = now.isoformat()
    payload["updated_at"] = now.isoformat()
    payload["resolved_treks"] = [t.model_dump(mode="json") for t in treks]
    payload["effective_noindex"] = eff_noindex

    encoded = json.dumps(payload)
    expires_at = now + _PREVIEW_TTL

    existing = (
        db.query(SeoPagePreview).filter(SeoPagePreview.token == token).first()
        if token
        else None
    )
    if existing is None:
        token = token_urlsafe(32)
        existing = SeoPagePreview(token=token, payload=encoded, expires_at=expires_at)
        db.add(existing)
    else:
        existing.payload = encoded
        existing.expires_at = expires_at
        token = existing.token

    db.commit()
    return PreviewSessionResponse(
        token=token,
        expires_at=expires_at,
        seo=report,
        matching_treks_count=len(treks),
    )


@router.get("/preview/{token}", response_model=SeoPagePublicResponse)
def get_preview_session(token: str, db: Session = Depends(get_db)):
    row = db.query(SeoPagePreview).filter(SeoPagePreview.token == token).first()
    if row is None or row.expires_at < datetime.utcnow():
        raise HTTPException(status_code=404, detail="Preview session not found or expired")
    return SeoPagePublicResponse.model_validate(json.loads(row.payload))


@router.get("/admin/list", response_model=PaginatedResponse[SeoPageListItem])
def admin_list_seo_pages(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    status_filter: Optional[str] = Query(None, alias="status"),
    page_type: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    q = db.query(SeoPage)
    if status_filter:
        q = q.filter(SeoPage.status == status_filter)
    if page_type:
        q = q.filter(SeoPage.page_type == page_type)
    if search and search.strip():
        pat = f"%{search.strip()}%"
        q = q.filter(or_(SeoPage.title.ilike(pat), SeoPage.slug.ilike(pat), SeoPage.h1.ilike(pat)))
    total = q.count()
    items = q.order_by(SeoPage.updated_at.desc(), SeoPage.id.desc()).offset(skip).limit(limit).all()
    return PaginatedResponse[SeoPageListItem](
        items=[SeoPageListItem.model_validate(p) for p in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/admin/{page_id}", response_model=SeoPageResponse)
def admin_get_seo_page(
    page_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    page = db.query(SeoPage).filter(SeoPage.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="SEO page not found")
    return page


@router.get("/admin/{page_id}/seo-report", response_model=SeoReportResponse)
def admin_get_seo_report(
    page_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    page = db.query(SeoPage).filter(SeoPage.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="SEO page not found")
    report, _ = _compute_score(db, _page_snapshot(page))
    return report


@router.get("/admin/{page_id}/revisions", response_model=List[SeoPageRevisionResponse])
def admin_list_revisions(
    page_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    page = db.query(SeoPage).filter(SeoPage.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="SEO page not found")
    revs = (
        db.query(SeoPageRevision)
        .filter(SeoPageRevision.page_id == page_id)
        .order_by(SeoPageRevision.created_at.desc(), SeoPageRevision.id.desc())
        .limit(50)
        .all()
    )
    return [
        SeoPageRevisionResponse(
            id=r.id,
            page_id=r.page_id,
            author_id=r.author_id,
            snapshot=json.loads(r.snapshot),
            created_at=r.created_at,
        )
        for r in revs
    ]


@router.post("/admin/{page_id}/revisions/{rev_id}/restore", response_model=SeoPageResponse)
def admin_restore_revision(
    page_id: int,
    rev_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    page = db.query(SeoPage).filter(SeoPage.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="SEO page not found")
    rev = (
        db.query(SeoPageRevision)
        .filter(SeoPageRevision.id == rev_id, SeoPageRevision.page_id == page_id)
        .first()
    )
    if not rev:
        raise HTTPException(status_code=404, detail="Revision not found")

    snap = json.loads(rev.snapshot)
    new_slug = snap.get("slug") or page.slug
    reason = slug_block_reason(db, new_slug, exclude_page_id=page.id)
    if reason:
        raise HTTPException(status_code=422, detail=f"Cannot restore slug '{new_slug}': {reason}")

    for field in _SNAPSHOT_FIELDS:
        if field not in snap:
            continue
        val = snap[field]
        if field in ("published_at", "last_reviewed_at") and isinstance(val, str):
            val = datetime.fromisoformat(val)
        setattr(page, field, val)

    report, _ = _compute_score(db, _page_snapshot(page))
    page.seo_score = report.score
    db.flush()
    _record_revision(db, page, _safe_author_id(current_admin))
    db.commit()
    db.refresh(page)
    return page


# ---------------------------------------------------------------------------
# Public list & CRUD
# ---------------------------------------------------------------------------


@router.get("", response_model=PaginatedResponse[SeoPageListItem])
def list_published_seo_pages(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """Public list of published, live SEO pages (used by sitemap.xml and llms.txt)."""
    now = datetime.utcnow()
    q = db.query(SeoPage).filter(
        SeoPage.status == "published",
        or_(SeoPage.published_at.is_(None), SeoPage.published_at <= now),
    )
    total = q.count()
    items = q.order_by(SeoPage.updated_at.desc(), SeoPage.id.desc()).offset(skip).limit(limit).all()
    return PaginatedResponse[SeoPageListItem](
        items=[SeoPageListItem.model_validate(p) for p in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.post("", response_model=SeoPageResponse, status_code=status.HTTP_201_CREATED)
def create_seo_page(
    body: SeoPageCreate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    reason = slug_block_reason(db, body.slug)
    if reason:
        raise HTTPException(status_code=422, detail=reason)

    payload = body.model_dump()
    payload["intro_html"] = sanitize_html(payload.get("intro_html"))
    payload["body_html"] = sanitize_html(payload.get("body_html"))
    if payload["status"] == "published" and payload.get("published_at") is None:
        payload["published_at"] = datetime.utcnow()

    report, _ = _compute_score(db, payload)
    payload["seo_score"] = report.score

    author_id = _safe_author_id(current_admin)
    page = SeoPage(**payload, author_id=author_id)
    db.add(page)
    db.flush()
    _record_revision(db, page, author_id)
    db.commit()
    db.refresh(page)
    return page


@router.put("/{page_id}", response_model=SeoPageResponse)
def update_seo_page(
    page_id: int,
    body: SeoPageUpdate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    page = db.query(SeoPage).filter(SeoPage.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="SEO page not found")

    updates = body.model_dump(exclude_unset=True)
    if "slug" in updates and updates["slug"] is not None:
        reason = slug_block_reason(db, updates["slug"], exclude_page_id=page.id)
        if reason:
            raise HTTPException(status_code=422, detail=reason)

    if "intro_html" in updates:
        updates["intro_html"] = sanitize_html(updates["intro_html"])
    if "body_html" in updates:
        updates["body_html"] = sanitize_html(updates["body_html"])

    for k, v in updates.items():
        setattr(page, k, v)

    if page.status == "published" and page.published_at is None:
        page.published_at = datetime.utcnow()

    report, _ = _compute_score(db, _page_snapshot(page))
    page.seo_score = report.score

    db.flush()
    _record_revision(db, page, _safe_author_id(current_admin))
    db.commit()
    db.refresh(page)
    return page


@router.delete("/{page_id}")
def delete_seo_page(
    page_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin_user),
):
    page = db.query(SeoPage).filter(SeoPage.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="SEO page not found")
    db.delete(page)
    db.commit()
    return {"message": "SEO page deleted"}


@router.get("/{slug}", response_model=SeoPagePublicResponse)
def get_published_seo_page(slug: str, db: Session = Depends(get_db)):
    norm = (slug or "").strip().lower().strip("/")
    page = db.query(SeoPage).filter(SeoPage.slug == norm).first()
    if not page or not _is_live(page):
        raise HTTPException(status_code=404, detail="SEO page not found")
    return _to_public_response(db, page)
