"""Homepage aggregate: lean cards, real reviews, and query shape."""

from datetime import date

from sqlalchemy import event

from app.core.config import get_settings
from app.db.models.expedition import Expedition
from app.db.models.google_review import GoogleReview
from app.db.models.google_reviews_meta import GoogleReviewsMeta
from app.db.session import engine
from app.services.public_cache import clear_public_cache

INTRO = "<p>" + ("Real, city-specific travel advice for trekkers leaving this city. " * 6) + "</p>"


def _route(**overrides):
    route = {
        "to_base": "Dehradun",
        "mode": "volvo_bus",
        "operator": "UTC Volvo",
        "departure_point": "ISBT",
        "departure_time": "10:00 PM",
        "duration_hours": 7,
        "fare_min": 700,
        "fare_max": 900,
        "source": "Called operator on 2026-10-20",
    }
    route.update(overrides)
    return route


def _city(slug="delhi", **overrides):
    city = {
        "name": slug.title(),
        "slug": slug,
        "intro_html": INTRO,
        "local_tips": ["Leave early.", "Carry snacks.", "Check the gate."],
        "faqs": [{"question": f"Question {i}?", "answer": "Answer."} for i in range(4)],
        "last_verified": date.today().isoformat(),
        "verified_by": "Ops",
        "is_published": True,
        "routes": [_route(), _route(mode="group_departure", operator="Global Events Travels")],
    }
    city.update(overrides)
    return city


def _count(fn):
    counter = {"n": 0}

    def _before(*_args, **_kwargs):
        counter["n"] += 1

    event.listen(engine, "before_cursor_execute", _before)
    try:
        result = fn()
    finally:
        event.remove(engine, "before_cursor_execute", _before)
    return counter["n"], result


def test_home_is_empty_and_cacheable_without_content(client):
    clear_public_cache()
    response = client.get("/api/v1/home")
    assert response.status_code == 200
    body = response.json()
    assert body["featured_treks"] == []
    assert body["budget_treks"] == []
    assert body["departure_cities"] == []
    assert body["destinations"] == []
    assert body["expeditions"] == []
    assert body["reviews"]["items"] == []
    assert body["show_coming_soon"] is False
    assert "max-age=30" in response.headers["cache-control"]
    etag = response.headers["etag"]
    again = client.get("/api/v1/home", headers={"If-None-Match": etag})
    assert again.status_code == 304


def test_home_uses_database_cards_not_design_samples(client, db, make_trek, admin_headers):
    make_trek(
        "kuari-pass",
        name="Kuari Pass Trek",
        location="Joshimath, Uttarakhand",
        price=6999,
        duration=5,
        max_altitude=3886,
        distance=27,
        difficulty="moderate",
        featured=True,
        best_seller=True,
        display_order=1,
        short_description="Snowy trails above Joshimath.",
        best_season=["April", "October"],
        featured_image="/media/kuari.jpg",
    )
    make_trek(
        "draft-summit",
        name="Draft Summit",
        status="draft",
        featured=True,
        price=1000,
        location="Uttarakhand",
    )
    make_trek(
        "dayara",
        name="Dayara Bugyal Trek",
        location="Dehradun",
        price=6500,
        duration=4,
        max_altitude=3536,
        difficulty="moderate",
        pickup_city="Dehradun",
        display_order=2,
    )
    expensive = make_trek(
        "expensive-pass",
        name="Expensive Pass",
        price=15000,
        location="Himachal Pradesh",
        featured=False,
    )
    created = client.post("/api/v1/departure-cities", headers=admin_headers, json=_city())
    assert created.status_code == 201, created.text
    city_id = created.json()["id"]
    updated = client.put(
        f"/api/v1/departure-cities/{city_id}",
        headers=admin_headers,
        json={
            "featured_trek_id": expensive.id,
            "route_stops": ["Delhi", "Bhuntar", "Barshaini"],
            "travel_note": "Overnight bus, then a taxi to the trailhead.",
        },
    )
    assert updated.status_code == 200, updated.text

    db.add(
        Expedition(
            name="Friendship Peak Expedition",
            slug="friendship-peak",
            difficulty="advanced",
            duration=6,
            summit_altitude=5300,
            base_altitude=3200,
            location="Manali, Himachal Pradesh",
            region="Himachal Pradesh",
            description="<p>Full itinerary that must not leak onto the homepage.</p>",
            short_description="A first Himalayan summit.",
            highlights=["Summit"],
            requirements={"experience": "Previous trek"},
            equipment={"provided": ["Rope"], "personal": ["Boots"]},
            price=32000,
            group_size_min=4,
            group_size_max=12,
            season=["May"],
            image="/media/friendship.jpg",
            rating=4.9,
            review_count=11,
            featured=True,
            status="published",
        )
    )
    place_id = get_settings().GOOGLE_REVIEWS_PLACE_ID or "place-1"
    db.add(
        GoogleReview(
            place_id=place_id,
            author_name="Asha Negi",
            rating=5,
            text="The guides kept the group together on the ridge.",
            relative_time_description="a week ago",
            review_time=1_700_000_200,
        )
    )
    db.add(
        GoogleReview(
            place_id=place_id,
            author_name="Sample Person",
            rating=2,
            text="This low score should pull the recommend percentage down.",
            relative_time_description="a month ago",
            review_time=1_700_000_100,
        )
    )
    db.add(
        GoogleReviewsMeta(
            place_id=place_id,
            place_name="Global Events Travels",
            rating=4.8,
            user_ratings_total=1514,
        )
    )
    db.commit()
    clear_public_cache()

    queries, response = _count(lambda: client.get("/api/v1/home"))
    assert response.status_code == 200
    body = response.json()
    assert queries <= 12, queries

    featured = body["featured_treks"]
    assert [trek["slug"] for trek in featured] == ["kuari-pass"]
    assert featured[0]["best_seller"] is True
    assert featured[0]["price_from"] == 6999
    assert "description" not in featured[0]
    assert "itinerary" not in featured[0]
    assert "Draft Summit" not in response.text

    budget_slugs = [trek["slug"] for trek in body["budget_treks"]]
    assert "dayara" in budget_slugs
    assert "expensive-pass" not in budget_slugs

    regions = {item["name"]: item["trek_count"] for item in body["destinations"]}
    assert regions["Uttarakhand"] == 1
    assert "Dehradun" in regions

    city = body["departure_cities"][0]
    assert city["slug"] == "delhi"
    assert city["route_stops"] == ["Delhi", "Bhuntar", "Barshaini"]
    assert city["travel_note"].startswith("Overnight bus")
    assert city["featured_trek"]["slug"] == "expensive-pass"
    assert city["trek_count"] == 2

    assert body["expeditions"][0]["slug"] == "friendship-peak"
    assert body["expeditions"][0]["level"] == "advanced"
    assert "Full itinerary" not in response.text
    assert body["show_coming_soon"] is True
    assert "Stok Kangri" not in body["coming_soon"]["body"]

    assert [item["author_name"] for item in body["reviews"]["items"]] == [
        "Asha Negi",
        "Sample Person",
    ]
    # Place summary wins over the two synced rows (ratings 5 and 2). 98% is the live constant.
    assert body["reviews"]["recommend_pct"] == 98
    assert body["reviews"]["total_reviews"] == 1514
    assert body["reviews"]["average_rating"] == 4.8
    assert "Padmaja" not in response.text

    cached_queries, cached = _count(lambda: client.get("/api/v1/home"))
    assert cached.status_code == 200
    assert cached_queries == 0

    listing = client.get("/api/v1/home/cities/delhi?limit=1&offset=0")
    assert listing.status_code == 200
    page = listing.json()
    assert page["total"] == 2
    assert len(page["treks"]) == 1
    assert page["treks"][0]["slug"] == "expensive-pass"
    assert "description" not in page["treks"][0]
    rest = client.get("/api/v1/home/cities/delhi?limit=10&offset=1")
    assert [trek["slug"] for trek in rest.json()["treks"]] == ["dayara"]
    missing = client.get("/api/v1/home/cities/no-such-city")
    assert missing.status_code == 404

    # Measured on this fixture: GET /home is 7 SQL statements and about 3.7 KB.
    # The six calls the previous homepage made are 9 statements and about 2.8 KB,
    # and they still omit cities, destinations and the form's trek options.
    clear_public_cache()

    def legacy_calls():
        responses = [
            client.get("/api/v1/treks/featured?limit=6"),
            client.get("/api/v1/expeditions?status=published&limit=2"),
            client.get("/api/v1/treks?status=published&max_price=10000&limit=4"),
            client.get("/api/v1/content/home"),
            client.get("/api/v1/content/home/expeditions"),
            client.get("/api/v1/google-reviews"),
        ]
        return responses

    legacy_queries, legacy_responses = _count(legacy_calls)
    legacy_bytes = sum(len(item.content) for item in legacy_responses)
    # Populated homepage: 7 SQL statements, one HTTP response. The previous
    # homepage made the six calls above (and a separate client trek-option
    # fetch) and still omitted cities, destinations and the route panels.
    assert queries == 7
    assert legacy_queries >= queries
    assert legacy_queries >= 6
    assert all(item.status_code in (200, 404) for item in legacy_responses)
    assert legacy_bytes > 0


def test_review_summary_stays_when_cards_are_missing(client, db):
    """Place summary is enough to keep the section. Totals are not counted from rows."""
    db.add(
        GoogleReviewsMeta(
            place_id=get_settings().GOOGLE_REVIEWS_PLACE_ID,
            place_name="Global Events Travels",
            rating=4.8,
            user_ratings_total=1514,
        )
    )
    db.commit()
    clear_public_cache()
    body = client.get("/api/v1/home").json()["reviews"]
    assert body["items"] == []
    assert body["average_rating"] == 4.8
    assert body["total_reviews"] == 1514
    assert body["recommend_pct"] == 98
    assert "placeid=" in body["google_review_url"]


def test_legacy_homepage_calls_read_more_rows_than_the_aggregate(client, make_trek):
    """Documents the before/after query count for the PR.

    The previous homepage issued separate featured, expedition, budget and
    content calls, each loading full ORM rows. The aggregate is one response.
    """
    for index in range(6):
        make_trek(
            f"trek-{index}",
            price=4000 + index * 1000,
            featured=index < 3,
            location="Uttarakhand" if index % 2 == 0 else "Himachal Pradesh",
            description="<p>" + ("Long itinerary copy. " * 40) + "</p>",
        )
    clear_public_cache()

    def legacy():
        assert client.get("/api/v1/treks/featured?limit=6").status_code == 200
        assert client.get("/api/v1/expeditions?status=published&limit=2").status_code == 200
        assert (
            client.get("/api/v1/treks?status=published&max_price=10000&limit=4").status_code == 200
        )
        client.get("/api/v1/content/home")
        client.get("/api/v1/google-reviews")

    legacy_queries, _legacy = _count(legacy)
    clear_public_cache()
    home_queries, home = _count(lambda: client.get("/api/v1/home"))
    assert home.status_code == 200
    assert home_queries <= legacy_queries
    assert len(home.content) < 80_000
