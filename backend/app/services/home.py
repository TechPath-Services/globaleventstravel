"""One-query-per-table assembly for the public homepage.

Card lists select only the columns a card renders. Descriptions, itineraries,
galleries and batches are not loaded.
"""

import json
from typing import Iterable, List, Optional, Sequence

from sqlalchemy import case, func
from sqlalchemy.orm import Session, load_only, selectinload

from app.core.config import get_settings
from app.db.models.expedition import Expedition
from app.db.models.google_review import GoogleReview
from app.db.models.google_reviews_meta import GoogleReviewsMeta
from app.db.models.marketing import DepartureCity
from app.db.models.page_content import PageSection
from app.db.models.trek import Trek
from app.models.home import (
    HomeCityCard,
    HomeCityListing,
    HomeCityTab,
    HomeComingSoon,
    HomeCta,
    HomeDestination,
    HomeExpeditionCard,
    HomeHero,
    HomeLeadForm,
    HomePayload,
    HomeReview,
    HomeReviews,
    HomeStat,
    HomeTrekCard,
    HomeTrekOption,
)
from app.services.marketing import city_bases, normalize_base

BUDGET_MAX_INR = 10000
FEATURED_LIMIT = 4
DESTINATION_LIMIT = 4
EXPEDITION_LIMIT = 12
REVIEW_LIMIT = 8
CITY_LISTING_MAX = 60

COMING_SOON_TITLE = "More Expeditions Coming Soon"
COMING_SOON_BODY = "More summits are being added. Stay tuned for announcements."

_TREK_COLUMNS = (
    Trek.id,
    Trek.slug,
    Trek.name,
    Trek.location,
    Trek.short_description,
    Trek.difficulty,
    Trek.duration,
    Trek.max_altitude,
    Trek.distance,
    Trek.best_season,
    Trek.price,
    Trek.featured_image,
    Trek.best_seller,
    Trek.rating,
    Trek.review_count,
    Trek.pickup_city,
    Trek.featured,
    Trek.display_order,
    Trek.status,
)


def _region_name(location: Optional[str]) -> str:
    text = (location or "").strip()
    if not text:
        return ""
    if "," in text:
        return text.split(",")[-1].strip()
    return text


def _card(trek: Trek) -> HomeTrekCard:
    season = trek.best_season if isinstance(trek.best_season, list) else []
    return HomeTrekCard(
        id=trek.id,
        slug=trek.slug,
        name=trek.name,
        location=trek.location or "",
        short_description=trek.short_description,
        difficulty=trek.difficulty,
        duration_days=trek.duration,
        max_altitude_m=trek.max_altitude or 0,
        distance_km=trek.distance,
        best_season=list(season),
        price_from=float(trek.price),
        image=trek.featured_image,
        best_seller=bool(trek.best_seller),
        rating=float(trek.rating or 0),
        review_count=int(trek.review_count or 0),
    )


def _published_treks(db: Session) -> List[Trek]:
    return (
        db.query(Trek).options(load_only(*_TREK_COLUMNS)).filter(Trek.status == "published").all()
    )


def _sort_listing(treks: Sequence[Trek]) -> List[Trek]:
    return sorted(treks, key=lambda trek: (trek.display_order or 0, trek.price, trek.name.lower()))


def _featured_treks(treks: Sequence[Trek]) -> List[HomeTrekCard]:
    chosen = [trek for trek in treks if trek.featured]
    chosen.sort(
        key=lambda trek: (
            trek.display_order or 0,
            0 if trek.best_seller else 1,
            -(trek.review_count or 0),
            trek.name.lower(),
        )
    )
    return [_card(trek) for trek in chosen[:FEATURED_LIMIT]]


def _budget_treks(treks: Sequence[Trek]) -> List[HomeTrekCard]:
    chosen = [trek for trek in treks if trek.price is not None and trek.price < BUDGET_MAX_INR]
    chosen.sort(key=lambda trek: (trek.price, trek.display_order or 0, trek.name.lower()))
    return [_card(trek) for trek in chosen[:FEATURED_LIMIT]]


def _destinations(treks: Sequence[Trek]) -> List[HomeDestination]:
    groups: dict = {}
    for trek in treks:
        name = _region_name(trek.location)
        if not name:
            continue
        bucket = groups.setdefault(name, {"count": 0, "image": None, "order": 10**9})
        bucket["count"] += 1
        if trek.featured_image and (trek.display_order or 0) < bucket["order"]:
            bucket["image"] = trek.featured_image
            bucket["order"] = trek.display_order or 0
    ranked = sorted(groups.items(), key=lambda item: (-item[1]["count"], item[0].lower()))
    return [
        HomeDestination(name=name, trek_count=data["count"], image=data["image"])
        for name, data in ranked[:DESTINATION_LIMIT]
    ]


def _expeditions(db: Session) -> List[HomeExpeditionCard]:
    rows = (
        db.query(Expedition)
        .options(
            load_only(
                Expedition.id,
                Expedition.slug,
                Expedition.name,
                Expedition.difficulty,
                Expedition.location,
                Expedition.short_description,
                Expedition.image,
                Expedition.duration,
                Expedition.summit_altitude,
                Expedition.group_size_min,
                Expedition.group_size_max,
                Expedition.rating,
                Expedition.review_count,
                Expedition.price,
                Expedition.featured,
                Expedition.status,
            )
        )
        .filter(Expedition.status == "published")
        .order_by(Expedition.featured.desc(), Expedition.id.asc())
        .limit(EXPEDITION_LIMIT)
        .all()
    )
    return [
        HomeExpeditionCard(
            id=row.id,
            slug=row.slug,
            name=row.name,
            level=row.difficulty,
            location=row.location,
            short_description=row.short_description,
            image=row.image,
            duration_days=row.duration,
            summit_altitude_m=row.summit_altitude,
            group_size_min=row.group_size_min,
            group_size_max=row.group_size_max,
            rating=float(row.rating or 0),
            review_count=int(row.review_count or 0),
            price_from=float(row.price),
        )
        for row in rows
    ]


def _show_coming_soon(count: int) -> bool:
    """Odd counts, and small even counts, get the extra coming-soon card."""
    return count > 0 and (count % 2 == 1 or count < 3)


def _reachable(city: DepartureCity, treks: Sequence[Trek]) -> List[Trek]:
    bases = {normalize_base(base) for base in city_bases(city)}
    matched = [
        trek for trek in treks if trek.pickup_city and normalize_base(trek.pickup_city) in bases
    ]
    ordered = _sort_listing(matched)
    if city.featured_trek_id:
        featured = next((trek for trek in treks if trek.id == city.featured_trek_id), None)
        if featured is not None:
            ordered = [featured] + [trek for trek in ordered if trek.id != featured.id]
    return ordered


def _cities(db: Session, treks: Sequence[Trek]) -> List[HomeCityCard]:
    rows = (
        db.query(DepartureCity)
        .options(
            selectinload(DepartureCity.routes),
            load_only(
                DepartureCity.id,
                DepartureCity.name,
                DepartureCity.slug,
                DepartureCity.is_published,
                DepartureCity.display_order,
                DepartureCity.featured_trek_id,
                DepartureCity.route_stops,
                DepartureCity.travel_note,
            ),
        )
        .filter(DepartureCity.is_published.is_(True))
        .order_by(DepartureCity.display_order.asc(), DepartureCity.name.asc())
        .all()
    )
    cards = []
    for city in rows:
        reachable = _reachable(city, treks)
        stops = [stop.strip() for stop in (city.route_stops or []) if str(stop).strip()]
        note = (city.travel_note or "").strip() or None
        cards.append(
            HomeCityCard(
                slug=city.slug,
                name=city.name,
                trek_count=len(reachable),
                featured_trek=_card(reachable[0]) if reachable else None,
                route_stops=stops,
                travel_note=note,
            )
        )
    return cards


def _json_list(raw: Optional[str]) -> list:
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
    except (TypeError, ValueError):
        return []
    return parsed if isinstance(parsed, list) else []


def _json_object(raw: Optional[str]) -> dict:
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
    except (TypeError, ValueError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _sections(db: Session) -> dict:
    rows = (
        db.query(PageSection)
        .options(
            load_only(
                PageSection.id,
                PageSection.page,
                PageSection.key,
                PageSection.title,
                PageSection.subtitle,
                PageSection.badge_text,
                PageSection.body_html,
                PageSection.image_url,
                PageSection.cta_label,
                PageSection.cta_url,
                PageSection.is_active,
            )
        )
        .filter(PageSection.page == "home", PageSection.is_active.is_(True))
        .all()
    )
    return {row.key: row for row in rows}


def _stats(sections: dict) -> List[HomeStat]:
    source = sections.get("hero_stats") or sections.get("stats")
    if source is None:
        return []
    stats = []
    for item in _json_list(source.body_html):
        if not isinstance(item, dict):
            continue
        value = str(item.get("value") or "").strip()
        label = str(item.get("label") or "").strip()
        if value and label:
            stats.append(HomeStat(value=value, label=label))
    return stats


def _text(value: Optional[str]) -> Optional[str]:
    cleaned = (value or "").strip()
    return cleaned or None


def _hero(sections: dict, treks: Sequence[Trek]) -> HomeHero:
    hero = sections.get("hero")
    primary = sections.get("hero_primary_cta")
    secondary = sections.get("hero_secondary_cta")
    lead = sections.get("lead_form")
    lead_body = _json_object(lead.body_html if lead else None)
    options = [
        HomeTrekOption(slug=trek.slug, name=trek.name)
        for trek in sorted(treks, key=lambda trek: trek.name.lower())[:100]
    ]
    return HomeHero(
        badge=_text(hero.badge_text) if hero else None,
        title=_text(hero.title) if hero else None,
        subtitle=_text(hero.subtitle) if hero else None,
        image_url=_text(hero.image_url) if hero else None,
        primary_cta_label=(
            _text(primary.cta_label) if primary and primary.cta_label else "Explore Treks"
        ),
        primary_cta_url=_text(primary.cta_url) if primary and primary.cta_url else "/treks",
        secondary_cta_label=(
            _text(secondary.cta_label)
            if secondary and secondary.cta_label
            else "Get Free Itinerary on WhatsApp"
        ),
        secondary_cta_url=(
            _text(secondary.cta_url) if secondary and secondary.cta_url else "#trek-guide"
        ),
        lead_form=HomeLeadForm(
            title=_text(lead.title) if lead and lead.title else "Get Your Free Trek Guide",
            subtitle=(
                _text(lead.subtitle)
                if lead and lead.subtitle
                else "Personalized itinerary sent to WhatsApp"
            ),
            cta_text=(
                _text(lead.cta_label)
                if lead and lead.cta_label
                else "Get Free Itinerary on WhatsApp"
            ),
            privacy_text=str(
                lead_body.get("privacy_text")
                or "Your data is 100% safe. We never share your information."
            ),
            success_message=str(
                lead_body.get("success_message")
                or "Your personalized trek itinerary will be sent to your WhatsApp shortly."
            ),
        ),
        trek_options=options,
    )


def _coming_soon(sections: dict, hero_image: Optional[str], count: int) -> Optional[HomeComingSoon]:
    if not _show_coming_soon(count):
        return None
    section = sections.get("expeditions_coming_soon")
    return HomeComingSoon(
        title=_text(section.title) if section and section.title else COMING_SOON_TITLE,
        body=_text(section.subtitle) if section and section.subtitle else COMING_SOON_BODY,
        image_url=(_text(section.image_url) if section else None) or hero_image,
    )


def _cta(sections: dict, hero_image: Optional[str]) -> HomeCta:
    section = sections.get("cta")
    return HomeCta(
        title=(
            _text(section.title) if section and section.title else "Ready for Your Next Adventure?"
        ),
        subtitle=(
            _text(section.subtitle)
            if section and section.subtitle
            else "Join thousands of trekkers who have explored the Himalayas with us."
        ),
        primary_label=(
            _text(section.cta_label) if section and section.cta_label else "Explore Treks"
        ),
        primary_url=_text(section.cta_url) if section and section.cta_url else "/treks",
        secondary_label="Contact Us",
        secondary_url="/contact",
        image_url=hero_image,
    )


def _reviews(db: Session) -> HomeReviews:
    settings = get_settings()
    place_id = settings.GOOGLE_REVIEWS_PLACE_ID or None
    review_filters = []
    meta_filters = []
    if place_id:
        review_filters.append(GoogleReview.place_id == place_id)
        meta_filters.append(GoogleReviewsMeta.place_id == place_id)
    rows = (
        db.query(GoogleReview)
        .filter(*review_filters)
        .order_by(GoogleReview.review_time.desc(), GoogleReview.id.desc())
        .limit(REVIEW_LIMIT)
        .all()
    )
    stored_count, recommended = (
        db.query(
            func.count(GoogleReview.id),
            func.coalesce(func.sum(case((GoogleReview.rating >= 4, 1), else_=0)), 0),
        )
        .filter(*review_filters)
        .one()
    )
    meta = (
        db.query(GoogleReviewsMeta)
        .filter(*meta_filters)
        .order_by(GoogleReviewsMeta.id.desc())
        .first()
    )
    items = [
        HomeReview(
            author_name=row.author_name,
            initial=(row.author_name or "?").strip()[:1].upper() or "?",
            rating=float(row.rating),
            text=row.text,
            relative_time=row.relative_time_description,
        )
        for row in rows
        if (row.text or "").strip()
    ]
    average = meta.rating if meta and meta.rating is not None else None
    total = (
        meta.user_ratings_total
        if meta and meta.user_ratings_total is not None
        else int(stored_count or 0)
    )
    if average is None and rows:
        average = round(sum(row.rating for row in rows) / len(rows), 2)
    recommend_pct = None
    if stored_count:
        recommend_pct = round(100 * int(recommended) / int(stored_count))
    review_url = None
    if place_id and (items or (meta and meta.rating is not None)):
        review_url = f"https://search.google.com/local/writereview?placeid={place_id}"
    return HomeReviews(
        items=items,
        average_rating=float(average) if average is not None else None,
        total_reviews=int(total or 0),
        recommend_pct=recommend_pct,
        google_review_url=review_url if items else None,
    )


def build_home(db: Session) -> HomePayload:
    treks = _published_treks(db)
    expeditions = _expeditions(db)
    sections = _sections(db)
    hero = _hero(sections, treks)
    return HomePayload(
        hero=hero,
        stats=_stats(sections),
        departure_cities=_cities(db, treks),
        featured_treks=_featured_treks(treks),
        destinations=_destinations(treks),
        budget_treks=_budget_treks(treks),
        expeditions=expeditions,
        coming_soon=_coming_soon(sections, hero.image_url, len(expeditions)),
        show_coming_soon=_show_coming_soon(len(expeditions)),
        cta=_cta(sections, hero.image_url),
        reviews=_reviews(db),
    )


def _published_city(db: Session, slug: str) -> Optional[DepartureCity]:
    return (
        db.query(DepartureCity)
        .options(selectinload(DepartureCity.routes))
        .filter(DepartureCity.slug == slug, DepartureCity.is_published.is_(True))
        .first()
    )


def build_city_listing(
    db: Session, slug: str, *, limit: int, offset: int
) -> Optional[HomeCityListing]:
    city = _published_city(db, slug)
    if city is None:
        return None
    treks = _published_treks(db)
    reachable = _reachable(city, treks)
    tabs = (
        db.query(DepartureCity.slug, DepartureCity.name)
        .filter(DepartureCity.is_published.is_(True))
        .order_by(DepartureCity.display_order.asc(), DepartureCity.name.asc())
        .all()
    )
    page = reachable[offset:][:limit]
    return HomeCityListing(
        slug=city.slug,
        name=city.name,
        total=len(reachable),
        limit=limit,
        offset=offset,
        treks=[_card(trek) for trek in page],
        cities=[HomeCityTab(slug=row.slug, name=row.name) for row in tabs],
    )


def iter_card_payloads(payload: HomePayload) -> Iterable[HomeTrekCard]:
    for trek in payload.featured_treks:
        yield trek
    for trek in payload.budget_treks:
        yield trek
    for city in payload.departure_cities:
        if city.featured_trek:
            yield city.featured_trek
