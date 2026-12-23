"""
Pydantic schemas for Dynamic SEO Pages and Admin Redirects.
"""

from datetime import date, datetime
from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.reserved_slugs import RESERVED_SEO_PAGE_SLUGS

PAGE_TYPES = "collection|season_month|region|budget|difficulty|city_hub|custom"
SCHEMA_TYPES = "CollectionPage|WebPage|Article"
STATUS_VALUES = "draft|published|archived"
SORT_VALUES = "display_order|price_asc|price_desc|duration_asc|rating_desc"


def _clean_blank(value: Any) -> Any:
    if isinstance(value, str) and not value.strip():
        return None
    return value


class TrekFilter(BaseModel):
    seasons: Optional[List[str]] = None
    difficulties: Optional[List[str]] = None
    min_price: Optional[float] = Field(None, ge=0)
    max_price: Optional[float] = Field(None, ge=0)
    min_duration: Optional[int] = Field(None, ge=1)
    max_duration: Optional[int] = Field(None, ge=1)
    location_contains: Optional[List[str]] = None
    pickup_city: Optional[str] = None
    sort: Optional[str] = Field("display_order", pattern=f"^({SORT_VALUES})$")

    @field_validator("pickup_city", mode="before")
    @classmethod
    def blank_pickup(cls, v: Any) -> Any:
        return _clean_blank(v)


class FaqItem(BaseModel):
    question: str = ""
    answer: str = ""


class HowToItem(BaseModel):
    step: str = ""
    text: str = ""


class RelatedLinkItem(BaseModel):
    title: str = ""
    url: str = ""
    type: Optional[str] = None  # blog | trek | page


class ResolvedTrekBatch(BaseModel):
    id: int
    start_date: date
    end_date: date
    total_seats: int
    booked_seats: int
    available_seats: int
    price_override: Optional[float] = None


class ResolvedTrek(BaseModel):
    id: int
    name: str
    slug: str
    short_description: Optional[str] = None
    difficulty: str
    duration: int
    max_altitude: int
    distance: Optional[float] = None
    price: float
    featured_image: Optional[str] = None
    location: str
    pickup_city: Optional[str] = None
    best_season: List[str] = Field(default_factory=list)
    rating: float = 0.0
    review_count: int = 0
    best_seller: bool = False
    featured: bool = False
    next_batch: Optional[ResolvedTrekBatch] = None
    upcoming_batches_count: int = 0


class SeoCheckItem(BaseModel):
    id: str
    label: str
    passed: bool
    points: int
    max_points: int
    detail: str


class SeoReportResponse(BaseModel):
    score: int
    passed: bool
    warning: Optional[str] = None
    checks: List[SeoCheckItem]


class SeoPageBaseFields(BaseModel):
    page_type: str = Field(default="collection", pattern=f"^({PAGE_TYPES})$")
    h1: Optional[str] = Field(None, max_length=255)
    subtitle: Optional[str] = Field(None, max_length=500)
    hero_image: Optional[str] = Field(None, max_length=500)
    hero_image_alt: Optional[str] = Field(None, max_length=500)
    answer_summary: Optional[str] = None
    intro_html: Optional[str] = None
    body_html: Optional[str] = None
    howto: Optional[List[HowToItem]] = None

    trek_filter: Optional[TrekFilter] = None
    pinned_trek_ids: Optional[List[int]] = None
    excluded_trek_ids: Optional[List[int]] = None
    min_treks: int = Field(default=3, ge=0, le=50)

    faqs: Optional[List[FaqItem]] = None
    related_links: Optional[List[RelatedLinkItem]] = None
    departure_city_id: Optional[int] = None

    meta_title: Optional[str] = Field(None, max_length=255)
    meta_description: Optional[str] = Field(None, max_length=500)
    focus_keyword: Optional[str] = Field(None, max_length=255)
    canonical_url: Optional[str] = Field(None, max_length=500)
    og_image: Optional[str] = Field(None, max_length=500)
    noindex: bool = False
    schema_type: str = Field(default="CollectionPage", pattern=f"^({SCHEMA_TYPES})$")

    status: str = Field(default="draft", pattern=f"^({STATUS_VALUES})$")
    published_at: Optional[datetime] = None
    last_reviewed_at: Optional[datetime] = None
    notes: Optional[str] = None

    @field_validator(
        "h1",
        "subtitle",
        "hero_image",
        "hero_image_alt",
        "answer_summary",
        "intro_html",
        "body_html",
        "meta_title",
        "meta_description",
        "focus_keyword",
        "canonical_url",
        "og_image",
        "notes",
        mode="before",
    )
    @classmethod
    def clean_empty_strings(cls, v: Any) -> Any:
        return _clean_blank(v)

    @field_validator("faqs", mode="after")
    @classmethod
    def clean_faqs(cls, v: Optional[List[FaqItem]]) -> Optional[List[FaqItem]]:
        if not v:
            return None
        cleaned = [
            FaqItem(question=item.question.strip(), answer=item.answer.strip())
            for item in v
            if item.question.strip() and item.answer.strip()
        ]
        return cleaned or None

    @field_validator("howto", mode="after")
    @classmethod
    def clean_howto(cls, v: Optional[List[HowToItem]]) -> Optional[List[HowToItem]]:
        if not v:
            return None
        cleaned = [
            HowToItem(step=item.step.strip(), text=item.text.strip())
            for item in v
            if item.step.strip() and item.text.strip()
        ]
        return cleaned or None

    @field_validator("related_links", mode="after")
    @classmethod
    def clean_related(cls, v: Optional[List[RelatedLinkItem]]) -> Optional[List[RelatedLinkItem]]:
        if not v:
            return None
        cleaned = [
            RelatedLinkItem(title=item.title.strip(), url=item.url.strip(), type=item.type)
            for item in v
            if item.title.strip() and item.url.strip()
        ]
        return cleaned or None


class SeoPageCreate(SeoPageBaseFields):
    title: str = Field(..., min_length=1, max_length=255)
    slug: str = Field(..., min_length=1, max_length=255, pattern="^[a-z0-9]+(?:-[a-z0-9]+)*$")

    @field_validator("slug")
    @classmethod
    def slug_not_reserved(cls, v: str) -> str:
        norm = v.strip().lower()
        if norm in RESERVED_SEO_PAGE_SLUGS:
            raise ValueError(f"Slug '{norm}' is reserved by an existing site route.")
        return norm


class SeoPageUpdate(SeoPageBaseFields):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    slug: Optional[str] = Field(
        None, min_length=1, max_length=255, pattern="^[a-z0-9]+(?:-[a-z0-9]+)*$"
    )
    page_type: Optional[str] = Field(None, pattern=f"^({PAGE_TYPES})$")  # type: ignore[assignment]
    min_treks: Optional[int] = Field(None, ge=0, le=50)  # type: ignore[assignment]
    noindex: Optional[bool] = None  # type: ignore[assignment]
    schema_type: Optional[str] = Field(None, pattern=f"^({SCHEMA_TYPES})$")  # type: ignore[assignment]
    status: Optional[str] = Field(None, pattern=f"^({STATUS_VALUES})$")  # type: ignore[assignment]

    @field_validator("slug")
    @classmethod
    def slug_not_reserved(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        norm = v.strip().lower()
        if norm in RESERVED_SEO_PAGE_SLUGS:
            raise ValueError(f"Slug '{norm}' is reserved by an existing site route.")
        return norm


class SeoPageListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    page_type: str
    title: str
    h1: Optional[str] = None
    answer_summary: Optional[str] = None
    hero_image: Optional[str] = None
    status: str
    noindex: bool = False
    seo_score: Optional[int] = None
    published_at: Optional[datetime] = None
    updated_at: datetime
    created_at: datetime


class SeoPageResponse(SeoPageBaseFields):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    title: str
    seo_score: Optional[int] = None
    author_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime


class SeoPagePublicResponse(SeoPageResponse):
    resolved_treks: List[ResolvedTrek] = Field(default_factory=list)
    effective_noindex: bool = False


class SeoPageRevisionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    page_id: int
    author_id: Optional[int] = None
    snapshot: dict[str, Any]
    created_at: datetime


class SlugCheckRequest(BaseModel):
    slug: str = Field(..., min_length=1, max_length=255)
    exclude_page_id: Optional[int] = None


class SlugCheckResponse(BaseModel):
    slug: str
    available: bool
    reason: Optional[str] = None


class PreviewSessionRequest(SeoPageBaseFields):
    token: Optional[str] = None
    title: str = Field(default="Untitled Preview", max_length=255)
    slug: str = Field(default="preview", max_length=255)


class PreviewSessionResponse(BaseModel):
    token: str
    expires_at: datetime
    seo: SeoReportResponse
    matching_treks_count: int


class MarkdownImportRequest(BaseModel):
    markdown: str = Field(..., min_length=1)
    overwrite: bool = False


class MarkdownImportPreviewResponse(BaseModel):
    fields: dict[str, Any]
    warnings: List[str] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)
    slug_available: bool = True
    slug_conflict_reason: Optional[str] = None
    seo: SeoReportResponse


class ResolveTreksPreviewRequest(BaseModel):
    trek_filter: Optional[TrekFilter] = None
    pinned_trek_ids: Optional[List[int]] = None
    excluded_trek_ids: Optional[List[int]] = None


class SeoRedirectCreate(BaseModel):
    source_path: str = Field(..., min_length=1, max_length=500)
    target_url: str = Field(..., min_length=1, max_length=1000)
    status_code: int = Field(default=301)
    is_active: bool = True
    notes: Optional[str] = Field(None, max_length=500)

    @field_validator("status_code")
    @classmethod
    def valid_code(cls, v: int) -> int:
        if v not in (301, 302, 307, 308):
            raise ValueError("status_code must be 301, 302, 307, or 308")
        return v


class SeoRedirectUpdate(BaseModel):
    source_path: Optional[str] = Field(None, min_length=1, max_length=500)
    target_url: Optional[str] = Field(None, min_length=1, max_length=1000)
    status_code: Optional[int] = None
    is_active: Optional[bool] = None
    notes: Optional[str] = Field(None, max_length=500)

    @field_validator("status_code")
    @classmethod
    def valid_code(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and v not in (301, 302, 307, 308):
            raise ValueError("status_code must be 301, 302, 307, or 308")
        return v


class SeoRedirectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_path: str
    target_url: str
    status_code: int
    is_active: bool
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
