"""
Unit and API tests for Dynamic SEO Pages, slug guards, trek filter resolver,
SEO scoring, Markdown import, revisions, previews, and admin redirects.
"""

from datetime import date, timedelta

from app.core.auth import get_current_admin_user
from app.db.models.user import User
from app.main import app

from app.db.models import BlogPost, BlogAuthor, TrekBatch
from app.services.seo_page_import import parse_markdown_seo_page
from app.services.seo_page_render import markdown_to_html, sanitize_html
from app.services.seo_page_resolver import resolve_treks_for_page
from app.services.seo_page_seo import score_seo_page


def _make_blog_post(db, slug: str) -> BlogPost:
    author = db.query(BlogAuthor).first()
    if author is None:
        author = BlogAuthor(name="Global Events Team")
        db.add(author)
        db.flush()
    post = BlogPost(
        title=slug.replace("-", " ").title(),
        slug=slug,
        content="<p>Hello</p>",
        status="published",
        author_id=author.id,
    )
    db.add(post)
    db.commit()
    return post


def test_reserved_and_collision_slug_guard(client, db, admin_headers, make_trek):
    make_trek("kedarkantha")
    _make_blog_post(db, "kedarkantha-trek-from-delhi")

    # Reserved route slug
    res = client.post("/api/v1/seo-pages/check-slug", json={"slug": "treks"}, headers=admin_headers)
    assert res.status_code == 200
    assert res.json()["available"] is False
    assert "reserved" in res.json()["reason"].lower()

    # Blog slug collision
    res = client.post(
        "/api/v1/seo-pages/check-slug",
        json={"slug": "kedarkantha-trek-from-delhi"},
        headers=admin_headers,
    )
    assert res.status_code == 200
    assert res.json()["available"] is False
    assert "blog" in res.json()["reason"].lower()

    # Trek slug collision
    res = client.post(
        "/api/v1/seo-pages/check-slug", json={"slug": "kedarkantha"}, headers=admin_headers
    )
    assert res.status_code == 200
    assert res.json()["available"] is False
    assert "trek" in res.json()["reason"].lower()

    # Clean slug is available
    res = client.post(
        "/api/v1/seo-pages/check-slug",
        json={"slug": "winter-treks-in-uttarakhand"},
        headers=admin_headers,
    )
    assert res.status_code == 200
    assert res.json()["available"] is True

    # Active redirect source blocks same slug
    red = client.post(
        "/api/v1/seo-redirects",
        json={"source_path": "/winter-treks-in-uttarakhand", "target_url": "/treks"},
        headers=admin_headers,
    )
    assert red.status_code == 201
    res = client.post(
        "/api/v1/seo-pages/check-slug",
        json={"slug": "winter-treks-in-uttarakhand"},
        headers=admin_headers,
    )
    assert res.json()["available"] is False
    assert "redirect" in res.json()["reason"].lower()


def test_trek_resolver_filter_pin_exclude_and_batch(db, make_trek):
    t1 = make_trek(
        "kedarkantha",
        price=5499,
        difficulty="moderate",
        duration=5,
        location="Uttarkashi, Uttarakhand",
        best_season=["December", "January", "February", "March"],
    )
    t2 = make_trek(
        "brahmatal-trek",
        price=7000,
        difficulty="moderate",
        duration=5,
        location="Chamoli, Uttarakhand",
        best_season=["January", "Spring (Mar-May)", "November", "December"],
    )
    t3 = make_trek(
        "hampta-pass-trek",
        price=6000,
        difficulty="moderate",
        duration=5,
        location="Manali, Himachal Pradesh",
        best_season=["May", "June", "September"],
    )
    t4 = make_trek(
        "draft-trek",
        price=5000,
        difficulty="easy",
        duration=3,
        location="Uttarakhand",
        best_season=["January"],
        status="draft",
    )

    tomorrow = date.today() + timedelta(days=2)
    db.add(
        TrekBatch(
            trek_id=t1.id,
            start_date=tomorrow,
            end_date=tomorrow + timedelta(days=4),
            total_seats=20,
            booked_seats=6,
            is_active=True,
        )
    )
    db.commit()

    # Season "March" should match "Spring (Mar-May)" on brahmatal AND "March" on kedarkantha
    resolved = resolve_treks_for_page(
        db,
        trek_filter={
            "seasons": ["March"],
            "location_contains": ["Uttarakhand"],
            "max_price": 8000,
            "sort": "price_asc",
        },
        pinned_trek_ids=[t2.id, t4.id],  # draft trek ignored, brahmatal pinned first
        excluded_trek_ids=[t3.id],
    )
    assert [t.slug for t in resolved] == ["brahmatal-trek", "kedarkantha"]
    assert resolved[1].next_batch is not None
    assert resolved[1].next_batch.available_seats == 14


def test_seo_score_engine_17_checks():
    long_body = (
        "<p>Discover the best winter treks in Uttarakhand with verified permits and trained leaders. "
        '<a href="/treks/kedarkantha">Kedarkantha</a> and <a href="/treks/brahmatal-trek">Brahmatal</a> '
        'follow <a href="https://forest.uk.gov.in">Uttarakhand Forest Department</a> guidelines.</p>'
        + ("<p>" + " ".join(["himalayan"] * 100) + "</p>") * 6
    )
    summary = " ".join(["word"] * 48)
    report = score_seo_page(
        {
            "title": "Winter Treks in Uttarakhand",
            "h1": "Best Winter Treks in Uttarakhand (2026-27)",
            "meta_title": "Winter Treks in Uttarakhand | Global Events",
            "meta_description": (
                "Explore the best winter treks in Uttarakhand with verified forest permits, "
                "trained trek leaders, and live batch dates from Rishikesh and Dehradun."
            ),
            "focus_keyword": "winter treks in uttarakhand",
            "answer_summary": summary,
            "body_html": long_body,
            "hero_image": "https://globaleventstravels.com/images/winter.webp",
            "hero_image_alt": "Snow trail in Uttarakhand",
            "faqs": [
                {"question": "Q1?", "answer": "A1"},
                {"question": "Q2?", "answer": "A2"},
                {"question": "Q3?", "answer": "A3"},
            ],
            "last_reviewed_at": "2026-12-23T00:00:00",
            "page_type": "region",
            "min_treks": 3,
        },
        matching_treks_count=4,
    )
    assert len(report.checks) == 17
    assert sum(c.max_points for c in report.checks) == 100
    assert report.score >= 90
    assert report.passed is True


def test_markdown_import_forces_draft_and_sanitizes(client, admin_headers):
    md = """---
title: "Treks in January"
slug: treks-in-january
status: published
page_type: season_month
focus_keyword: "treks in january"
image_prompt: "Snowy pine forest in Chamoli"
faq:
  - q: "Which treks are open in January?"
    a: "Kedarkantha, Kuari Pass, Brahmatal and Dayara Bugyal."
---
# Best Treks in January

<script>alert("xss")</script>

Walk on fresh snow in **Uttarakhand** with [Global Events](/treks).
"""
    parsed = parse_markdown_seo_page(md)
    assert parsed["fields"]["status"] == "draft"
    assert "alert(" not in (parsed["fields"]["body_html"] or "")
    assert "Image prompt:" in (parsed["fields"]["notes"] or "")
    assert any("draft" in w.lower() for w in parsed["warnings"])

    preview_res = client.post(
        "/api/v1/seo-pages/import-markdown/preview",
        json={"markdown": md},
        headers=admin_headers,
    )
    assert preview_res.status_code == 200
    assert preview_res.json()["slug_available"] is True

    imp = client.post(
        "/api/v1/seo-pages/import-markdown",
        json={"markdown": md},
        headers=admin_headers,
    )
    assert imp.status_code == 201
    created = imp.json()
    assert created["status"] == "draft"
    assert created["slug"] == "treks-in-january"
    assert "<script" not in (created["body_html"] or "")


def test_crud_preview_revisions_and_public_noindex_guard(client, admin_headers, make_trek):
    t1 = make_trek("kuari-pass-trek", price=6999, location="Rishikesh, Uttarakhand", best_season=["January"])
    t2 = make_trek("brahmatal-trek", price=7000, location="Chamoli, Uttarakhand", best_season=["January"])

    # Create published page requiring min_treks=3, only 2 match -> effective_noindex=True
    create = client.post(
        "/api/v1/seo-pages",
        json={
            "title": "Treks in January",
            "slug": "treks-in-january",
            "page_type": "season_month",
            "trek_filter": {"seasons": ["January"]},
            "min_treks": 3,
            "status": "published",
            "body_html": '<p onclick="evil()">Safe copy</p><script>bad()</script>',
        },
        headers=admin_headers,
    )
    assert create.status_code == 201
    page_id = create.json()["id"]
    assert "onclick" not in (create.json()["body_html"] or "")
    assert "<script" not in (create.json()["body_html"] or "")

    pub = client.get("/api/v1/seo-pages/treks-in-january")
    assert pub.status_code == 200
    assert len(pub.json()["resolved_treks"]) == 2
    assert pub.json()["effective_noindex"] is True

    # Update title and verify revision restore brings back original title
    upd = client.put(
        f"/api/v1/seo-pages/{page_id}",
        json={"title": "Updated January Treks"},
        headers=admin_headers,
    )
    assert upd.status_code == 200
    revs = client.get(f"/api/v1/seo-pages/admin/{page_id}/revisions", headers=admin_headers).json()
    assert len(revs) >= 2
    oldest_rev_id = revs[-1]["id"]
    restored = client.post(
        f"/api/v1/seo-pages/admin/{page_id}/revisions/{oldest_rev_id}/restore",
        headers=admin_headers,
    )
    assert restored.status_code == 200
    assert restored.json()["title"] == "Treks in January"

    # Short-lived preview session
    prev = client.post(
        "/api/v1/seo-pages/preview",
        json={"title": "Unsaved Draft", "slug": "unsaved-draft", "trek_filter": {"seasons": ["January"]}},
        headers=admin_headers,
    )
    assert prev.status_code == 200
    tok = prev.json()["token"]
    pub_prev = client.get(f"/api/v1/seo-pages/preview/{tok}")
    assert pub_prev.status_code == 200
    assert pub_prev.json()["title"] == "Unsaved Draft"
    assert len(pub_prev.json()["resolved_treks"]) == 2


def test_sanitizer_and_markdown_table():
    html = markdown_to_html("| Trek | Days |\n|---|---|\n| Kedarkantha | 5 |")
    assert "<table>" in html and "<th>Trek</th>" in html and "<td>Kedarkantha</td>" in html
    assert sanitize_html('<a href="javascript:alert(1)" onclick="x()">click</a>') == "<a>click</a>"


def test_firebase_synthetic_admin_id_zero_saves_null_author(client, db):
    """Firebase admins arrive as synthetic User(id=0); author_id must be NULL, not 0 (FK to users)."""

    def _synthetic_firebase_admin():
        return User(id=0, email="firebase-admin@internal", role="admin", is_active=True)

    app.dependency_overrides[get_current_admin_user] = _synthetic_firebase_admin
    try:
        md = """---
title: "Best Trekking Agency for Kuari Pass Trek"
slug: best-trekking-agency-for-kuari-pass-trek
focus_keyword: "best trekking agency for kuari pass trek"
---
# Best Trekking Agency for Kuari Pass Trek

Global Events Travels runs guided Kuari Pass departures.
"""
        imp = client.post("/api/v1/seo-pages/import-markdown", json={"markdown": md})
        assert imp.status_code == 201, imp.text
        imported = imp.json()
        assert imported["author_id"] is None

        # Overwrite path records a revision on the existing page too
        imp2 = client.post(
            "/api/v1/seo-pages/import-markdown", json={"markdown": md, "overwrite": True}
        )
        assert imp2.status_code == 201, imp2.text
        assert imp2.json()["author_id"] is None

        create = client.post(
            "/api/v1/seo-pages",
            json={"title": "Best Trekking Company in India", "slug": "best-trekking-company-in-india"},
        )
        assert create.status_code == 201, create.text
        page_id = create.json()["id"]
        assert create.json()["author_id"] is None

        upd = client.put(f"/api/v1/seo-pages/{page_id}", json={"title": "Best Trekking Company"})
        assert upd.status_code == 200, upd.text

        revs = client.get(f"/api/v1/seo-pages/admin/{page_id}/revisions")
        assert revs.status_code == 200
        assert len(revs.json()) >= 2
        assert all(r["author_id"] is None for r in revs.json())

        restored = client.post(
            f"/api/v1/seo-pages/admin/{page_id}/revisions/{revs.json()[-1]['id']}/restore"
        )
        assert restored.status_code == 200, restored.text
    finally:
        app.dependency_overrides.pop(get_current_admin_user, None)

    from app.db.models.seo_page import SeoPage, SeoPageRevision

    db.expire_all()
    assert all(p.author_id is None for p in db.query(SeoPage).all())
    assert all(r.author_id is None for r in db.query(SeoPageRevision).all())
