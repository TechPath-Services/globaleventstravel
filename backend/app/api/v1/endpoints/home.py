"""Public homepage aggregate and lean city listings."""

import hashlib
import json

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy.orm import Session

from app.core.deps import get_db
from app.models.home import HomeCityListing, HomePayload
from app.services.home import CITY_LISTING_MAX, build_city_listing, build_home
from app.services.public_cache import cache_get, cache_set

router = APIRouter()

_CACHE_CONTROL = "public, max-age=30, stale-while-revalidate=60"


def _etag(payload: dict) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    digest = hashlib.sha256(raw.encode()).hexdigest()[:20]
    return f'"{digest}"'


def _serve(request: Request, response: Response, cache_key: str, payload: dict):
    tag = _etag(payload)
    response.headers["Cache-Control"] = _CACHE_CONTROL
    response.headers["ETag"] = tag
    if request.headers.get("if-none-match") == tag:
        return Response(
            status_code=304,
            headers={"Cache-Control": _CACHE_CONTROL, "ETag": tag},
        )
    cache_set(cache_key, payload)
    return payload


@router.get("", response_model=HomePayload)
def get_home(request: Request, response: Response, db: Session = Depends(get_db)):
    """
    Homepage sections in one response.

    Card objects omit itineraries and long descriptions. The payload is cached
    in-process for a short TTL and sent with an ETag so admin edits show up
    quickly without a client waterfall.
    """
    cached = cache_get("home:v1")
    if cached is None:
        cached = build_home(db).model_dump(mode="json")
    return _serve(request, response, "home:v1", cached)


@router.get("/cities/{slug}", response_model=HomeCityListing)
def get_city_treks(
    slug: str,
    request: Request,
    response: Response,
    limit: int = Query(CITY_LISTING_MAX, ge=1, le=CITY_LISTING_MAX),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """Published treks reachable from one departure city, card fields only."""
    cache_key = f"home-city:{slug}:{limit}:{offset}"
    cached = cache_get(cache_key)
    if cached is None:
        listing = build_city_listing(db, slug, limit=limit, offset=offset)
        if listing is None:
            raise HTTPException(status_code=404, detail="City not found")
        cached = listing.model_dump(mode="json")
    return _serve(request, response, cache_key, cached)
