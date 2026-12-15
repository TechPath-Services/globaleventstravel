"""Lean payloads for the public homepage and city listing."""

from typing import List, Optional

from pydantic import BaseModel, Field


class HomeTrekCard(BaseModel):
    """Card fields only. Full descriptions and itineraries are omitted."""

    id: int
    slug: str
    name: str
    location: str
    short_description: Optional[str] = None
    difficulty: str
    duration_days: int
    max_altitude_m: int
    distance_km: Optional[float] = None
    best_season: List[str] = Field(default_factory=list)
    price_from: float
    image: Optional[str] = None
    best_seller: bool = False
    rating: float = 0
    review_count: int = 0


class HomeExpeditionCard(BaseModel):
    id: int
    slug: str
    name: str
    level: str
    location: str
    short_description: str
    image: Optional[str] = None
    duration_days: int
    summit_altitude_m: int
    group_size_min: int
    group_size_max: int
    rating: float = 0
    review_count: int = 0
    price_from: float


class HomeDestination(BaseModel):
    name: str
    trek_count: int
    image: Optional[str] = None


class HomeCityCard(BaseModel):
    slug: str
    name: str
    trek_count: int
    featured_trek: Optional[HomeTrekCard] = None
    route_stops: List[str] = Field(default_factory=list)
    travel_note: Optional[str] = None


class HomeStat(BaseModel):
    value: str
    label: str


class HomeTrekOption(BaseModel):
    slug: str
    name: str


class HomeLeadForm(BaseModel):
    title: str
    subtitle: str
    cta_text: str
    privacy_text: str
    success_message: str


class HomeHero(BaseModel):
    badge: Optional[str] = None
    title: Optional[str] = None
    subtitle: Optional[str] = None
    image_url: Optional[str] = None
    primary_cta_label: str
    primary_cta_url: str
    secondary_cta_label: str
    secondary_cta_url: str
    lead_form: HomeLeadForm
    trek_options: List[HomeTrekOption]


class HomeComingSoon(BaseModel):
    title: str
    body: str
    image_url: Optional[str] = None


class HomeCta(BaseModel):
    title: str
    subtitle: str
    primary_label: str
    primary_url: str
    secondary_label: str
    secondary_url: str
    image_url: Optional[str] = None


class HomeReview(BaseModel):
    author_name: str
    initial: str
    rating: float
    text: str
    relative_time: Optional[str] = None


class HomeReviews(BaseModel):
    items: List[HomeReview] = Field(default_factory=list)
    average_rating: Optional[float] = None
    total_reviews: int = 0
    # Share of synced Google reviews rated 4 or 5. Not a separate survey.
    recommend_pct: Optional[int] = None
    google_review_url: Optional[str] = None


class HomePayload(BaseModel):
    hero: HomeHero
    stats: List[HomeStat]
    departure_cities: List[HomeCityCard]
    featured_treks: List[HomeTrekCard]
    destinations: List[HomeDestination]
    budget_treks: List[HomeTrekCard]
    expeditions: List[HomeExpeditionCard]
    coming_soon: Optional[HomeComingSoon] = None
    show_coming_soon: bool = False
    cta: HomeCta
    reviews: HomeReviews


class HomeCityTab(BaseModel):
    slug: str
    name: str


class HomeCityListing(BaseModel):
    slug: str
    name: str
    total: int
    limit: int
    offset: int
    treks: List[HomeTrekCard]
    cities: List[HomeCityTab]
