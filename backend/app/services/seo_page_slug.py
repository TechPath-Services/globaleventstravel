"""Slug normalization and collision checks for Dynamic SEO Pages."""

from __future__ import annotations

import re
from typing import Optional

from sqlalchemy.orm import Session

from app.core.reserved_slugs import RESERVED_SEO_PAGE_SLUGS
from app.db.models.blog import BlogPost
from app.db.models.seo_page import SeoPage, SeoRedirect
from app.db.models.trek import Trek

_SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def normalize_slug(raw: str) -> str:
    value = (raw or "").strip().lower().strip("/")
    value = re.sub(r"[^a-z0-9-]+", "-", value)
    value = re.sub(r"-{2,}", "-", value).strip("-")
    return value


def normalize_redirect_source(raw: str) -> str:
    value = (raw or "").strip().lower()
    if not value.startswith("/"):
        value = f"/{value}"
    value = re.sub(r"/{2,}", "/", value)
    if len(value) > 1:
        value = value.rstrip("/")
    return value


def slug_block_reason(
    db: Session,
    slug: str,
    *,
    exclude_page_id: Optional[int] = None,
) -> Optional[str]:
    """Return a human-readable conflict message, or None when the slug is available."""
    normalized = (slug or "").strip().lower().strip("/")
    if not normalized or not _SLUG_PATTERN.match(normalized):
        return "Slug must use lowercase letters, numbers, and single hyphens only."

    if normalized in RESERVED_SEO_PAGE_SLUGS:
        return f"Slug '{normalized}' is reserved by an existing site route."

    page_q = db.query(SeoPage.id).filter(SeoPage.slug == normalized)
    if exclude_page_id is not None:
        page_q = page_q.filter(SeoPage.id != exclude_page_id)
    if page_q.first() is not None:
        return "An SEO page with this slug already exists."

    if db.query(BlogPost.id).filter(BlogPost.slug == normalized).first() is not None:
        return "A blog post already uses this slug (root URLs 301 to /blog/{slug})."

    if db.query(Trek.id).filter(Trek.slug == normalized).first() is not None:
        return "A trek already uses this slug."

    source = f"/{normalized}"
    if (
        db.query(SeoRedirect.id)
        .filter(SeoRedirect.source_path == source, SeoRedirect.is_active.is_(True))
        .first()
        is not None
    ):
        return f"An active redirect already uses {source}."

    return None
