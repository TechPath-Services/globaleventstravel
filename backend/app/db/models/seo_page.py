"""
Dynamic SEO landing page models: pages, revisions, short-lived previews, and admin redirects.
"""

from datetime import datetime
from typing import Any, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class SeoPage(Base):
    """Admin-managed dynamic SEO landing page served at globaleventstravels.com/{slug}."""

    __tablename__ = "seo_pages"
    __table_args__ = (
        Index("ix_seo_pages_status_noindex", "status", "noindex"),
        Index("ix_seo_pages_page_type", "page_type"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    slug: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    # collection | season_month | region | budget | difficulty | city_hub | custom
    page_type: Mapped[str] = mapped_column(String(40), nullable=False, default="collection")

    # Content
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    h1: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    subtitle: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    hero_image: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    hero_image_alt: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    answer_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    intro_html: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    body_html: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    howto: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(JSON, nullable=True)

    # Dynamic trek selection rules
    trek_filter: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    pinned_trek_ids: Mapped[Optional[list[int]]] = mapped_column(JSON, nullable=True)
    excluded_trek_ids: Mapped[Optional[list[int]]] = mapped_column(JSON, nullable=True)
    min_treks: Mapped[int] = mapped_column(Integer, nullable=False, default=3)

    # Structured data & internal linking
    faqs: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    related_links: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    departure_city_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("departure_cities.id", ondelete="SET NULL"), nullable=True
    )

    # SEO fields
    meta_title: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    meta_description: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    focus_keyword: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    canonical_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    og_image: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    noindex: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    # CollectionPage | WebPage | Article
    schema_type: Mapped[str] = mapped_column(String(32), nullable=False, default="CollectionPage")

    # Publishing & workflow
    # draft | published | archived
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft", index=True)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    last_reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    seo_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    author_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    revisions: Mapped[List["SeoPageRevision"]] = relationship(
        "SeoPageRevision",
        back_populates="page",
        cascade="all, delete-orphan",
        order_by="SeoPageRevision.created_at.desc()",
    )


class SeoPageRevision(Base):
    """Snapshot of a SeoPage taken on each save so an editor can restore earlier versions."""

    __tablename__ = "seo_page_revisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    page_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("seo_pages.id", ondelete="CASCADE"), nullable=False, index=True
    )
    author_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    snapshot: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    page: Mapped["SeoPage"] = relationship("SeoPage", back_populates="revisions")


class SeoPagePreview(Base):
    """Short-lived token holding unsaved editor state for the public /preview/{token} route."""

    __tablename__ = "seo_page_previews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    token: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    payload: Mapped[str] = mapped_column(Text, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class SeoRedirect(Base):
    """Admin-managed URL redirect applied by the Astro storefront middleware."""

    __tablename__ = "seo_redirects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    # Stored lowercase without trailing slash, e.g. "/old-slug"
    source_path: Mapped[str] = mapped_column(String(500), unique=True, nullable=False, index=True)
    target_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    status_code: Mapped[int] = mapped_column(Integer, nullable=False, default=301)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    notes: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )
