"""Live trek resolver for Dynamic SEO Pages.

Evaluates trek_filter + pinned_trek_ids - excluded_trek_ids against published treks
and attaches the next upcoming active TrekBatch for live price/date/seat display.
"""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional, Sequence, Set

from sqlalchemy.orm import Session, joinedload

from app.db.models.trek import Trek, TrekBatch
from app.models.seo_page import ResolvedTrek, ResolvedTrekBatch, TrekFilter

_MONTH_ALIASES: Dict[str, Set[str]] = {
    "january": {"january", "jan", "winter"},
    "february": {"february", "feb", "winter"},
    "march": {"march", "mar", "spring"},
    "april": {"april", "apr", "spring"},
    "may": {"may", "spring", "summer"},
    "june": {"june", "jun", "summer"},
    "july": {"july", "jul", "monsoon"},
    "august": {"august", "aug", "monsoon"},
    "september": {"september", "sep", "sept", "autumn", "post-monsoon"},
    "october": {"october", "oct", "autumn", "post-monsoon"},
    "november": {"november", "nov", "autumn", "winter"},
    "december": {"december", "dec", "winter"},
}

_SEASON_TO_MONTHS: Dict[str, Set[str]] = {
    "winter": {"december", "january", "february", "march", "dec", "jan", "feb", "mar", "winter"},
    "spring": {"march", "april", "may", "mar", "apr", "spring"},
    "summer": {"april", "may", "june", "apr", "jun", "summer"},
    "monsoon": {"july", "august", "september", "jul", "aug", "sep", "sept", "monsoon"},
    "autumn": {"september", "october", "november", "sep", "sept", "oct", "nov", "autumn"},
}


def _tokens_for_season_query(q: str) -> Set[str]:
    low = q.strip().lower()
    if low in _SEASON_TO_MONTHS:
        return _SEASON_TO_MONTHS[low]
    for full in _MONTH_ALIASES:
        if low == full or low == full[:3]:
            return {full, full[:3]}
    return {low}


def _matches_seasons(best_season: Any, wanted: Sequence[str]) -> bool:
    if not wanted:
        return True
    raw_list = best_season if isinstance(best_season, list) else []
    haystack = " ".join(str(x).lower() for x in raw_list)
    if not haystack:
        return False
    for q in wanted:
        if not q or not q.strip():
            continue
        tokens = _tokens_for_season_query(q)
        if any(tok in haystack for tok in tokens):
            return True
    return False


def _matches_filter(trek: Trek, flt: TrekFilter) -> bool:
    if flt.seasons:
        if not _matches_seasons(trek.best_season, flt.seasons):
            return False

    if flt.difficulties:
        allowed = {d.strip().lower() for d in flt.difficulties if d and d.strip()}
        if allowed and (trek.difficulty or "").strip().lower() not in allowed:
            return False

    if flt.min_price is not None and trek.price < flt.min_price:
        return False
    if flt.max_price is not None and trek.price > flt.max_price:
        return False

    if flt.min_duration is not None and trek.duration < flt.min_duration:
        return False
    if flt.max_duration is not None and trek.duration > flt.max_duration:
        return False

    if flt.location_contains:
        terms = [t.strip().lower() for t in flt.location_contains if t and t.strip()]
        if terms:
            loc = f"{trek.location or ''} {trek.pickup_city or ''}".lower()
            if not any(term in loc for term in terms):
                return False

    if flt.pickup_city:
        want_city = flt.pickup_city.strip().lower()
        actual = (trek.pickup_city or "").strip().lower()
        loc = (trek.location or "").strip().lower()
        if want_city not in actual and want_city not in loc:
            return False

    return True


def _has_active_filter(flt: Optional[TrekFilter]) -> bool:
    if flt is None:
        return False
    return bool(
        (flt.seasons and any(s.strip() for s in flt.seasons))
        or (flt.difficulties and any(d.strip() for d in flt.difficulties))
        or flt.min_price is not None
        or flt.max_price is not None
        or flt.min_duration is not None
        or flt.max_duration is not None
        or (flt.location_contains and any(x.strip() for x in flt.location_contains))
        or (flt.pickup_city and flt.pickup_city.strip())
    )


def _to_resolved_trek(trek: Trek, today: date) -> ResolvedTrek:
    upcoming: List[TrekBatch] = sorted(
        [b for b in (trek.batches or []) if b.is_active and b.start_date >= today],
        key=lambda b: b.start_date,
    )
    next_batch: Optional[ResolvedTrekBatch] = None
    if upcoming:
        nb = upcoming[0]
        avail = max(0, (nb.total_seats or 0) - (nb.booked_seats or 0))
        next_batch = ResolvedTrekBatch(
            id=nb.id,
            start_date=nb.start_date,
            end_date=nb.end_date,
            total_seats=nb.total_seats,
            booked_seats=nb.booked_seats,
            available_seats=avail,
            price_override=nb.price_override,
        )

    best_season = trek.best_season if isinstance(trek.best_season, list) else []
    return ResolvedTrek(
        id=trek.id,
        name=trek.name,
        slug=trek.slug,
        short_description=trek.short_description,
        difficulty=trek.difficulty,
        duration=trek.duration,
        max_altitude=trek.max_altitude,
        distance=trek.distance,
        price=trek.price,
        featured_image=trek.featured_image,
        location=trek.location or "",
        pickup_city=trek.pickup_city,
        best_season=[str(x) for x in best_season],
        rating=trek.rating or 0.0,
        review_count=trek.review_count or 0,
        best_seller=bool(trek.best_seller),
        featured=bool(trek.featured),
        next_batch=next_batch,
        upcoming_batches_count=len(upcoming),
    )


def _sort_treks(treks: List[Trek], sort: Optional[str]) -> List[Trek]:
    mode = (sort or "display_order").strip().lower()
    if mode == "price_asc":
        return sorted(treks, key=lambda t: (t.price, t.display_order, t.id))
    if mode == "price_desc":
        return sorted(treks, key=lambda t: (-t.price, t.display_order, t.id))
    if mode == "duration_asc":
        return sorted(treks, key=lambda t: (t.duration, t.price, t.id))
    if mode == "rating_desc":
        return sorted(treks, key=lambda t: (-(t.rating or 0.0), -(t.review_count or 0), t.id))
    return sorted(treks, key=lambda t: (t.display_order, -int(bool(t.best_seller)), t.id))


def resolve_treks_for_page(
    db: Session,
    *,
    trek_filter: Optional[dict[str, Any]] = None,
    pinned_trek_ids: Optional[Sequence[int]] = None,
    excluded_trek_ids: Optional[Sequence[int]] = None,
    today: Optional[date] = None,
) -> List[ResolvedTrek]:
    """Resolve published treks for a Dynamic SEO Page."""
    ref_day = today or date.today()
    excluded = {int(tid) for tid in (excluded_trek_ids or [])}
    pinned = [int(tid) for tid in (pinned_trek_ids or []) if int(tid) not in excluded]
    flt = TrekFilter.model_validate(trek_filter) if trek_filter else None

    if not pinned and not _has_active_filter(flt):
        return []

    published: List[Trek] = (
        db.query(Trek)
        .options(joinedload(Trek.batches))
        .filter(Trek.status == "published")
        .all()
    )
    by_id = {t.id: t for t in published}

    result: List[Trek] = []
    seen: Set[int] = set()

    for tid in pinned:
        t = by_id.get(tid)
        if t is not None and tid not in seen:
            result.append(t)
            seen.add(tid)

    if _has_active_filter(flt) and flt is not None:
        matched = [
            t
            for t in published
            if t.id not in seen and t.id not in excluded and _matches_filter(t, flt)
        ]
        result.extend(_sort_treks(matched, flt.sort))

    return [_to_resolved_trek(t, ref_day) for t in result]
