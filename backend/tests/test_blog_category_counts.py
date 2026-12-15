"""Blog category counts and category filtering for the public blog page."""

from sqlalchemy import event

from app.db.models.blog import BlogAuthor, BlogCategory, BlogPost
from app.db.session import engine

DEAL_SLUG = "unbelievable-kedarkantha-trek-deals-you-cant-resist"


def _seed(db):
    author = BlogAuthor(name="Guide")
    tech = BlogCategory(name="Technology", slug="technology", display_order=0, is_active=True)
    blog = BlogCategory(name="Blog", slug="blog", display_order=1, is_active=True)
    empty = BlogCategory(name="Gear", slug="gear", display_order=2, is_active=True)
    db.add_all([author, tech, blog, empty])
    db.commit()

    def post(slug, category, status="published"):
        return BlogPost(
            title=slug.replace("-", " "),
            slug=slug,
            content="<p>Notes</p>",
            status=status,
            author_id=author.id,
            category_id=category.id,
            content_type="html",
        )

    db.add_all([
        post("tech-one", tech),
        post("tech-draft", tech, status="draft"),
        post("blog-one", blog),
        post("blog-two", blog),
        post("blog-archived", blog, status="archived"),
        post(DEAL_SLUG, blog),  # published but redirected on the public site
    ])
    db.commit()
    return tech, blog, empty


def test_category_list_counts_published_posts_only(client, db):
    _seed(db)
    res = client.get("/api/v1/blog/categories", params={"active_only": "true"})
    assert res.status_code == 200
    counts = {c["slug"]: c["post_count"] for c in res.json()}
    assert counts == {"technology": 1, "blog": 2, "gear": 0}


def test_category_counts_match_category_filter(client, db):
    _seed(db)
    counts = {c["slug"]: c["post_count"] for c in client.get("/api/v1/blog/categories").json()}
    for slug, expected in counts.items():
        res = client.get(
            "/api/v1/blog/posts",
            params={"category": slug, "status": "published", "hide_redirected": "true", "limit": 50},
        )
        assert res.status_code == 200
        assert res.json()["total"] == expected, slug


def test_category_counts_use_single_query(client, db):
    _seed(db)
    statements = []

    def before(conn, cursor, statement, parameters, context, executemany):
        if "blog_categories" in statement.lower():
            statements.append(statement)

    event.listen(engine, "before_cursor_execute", before)
    try:
        res = client.get("/api/v1/blog/categories")
    finally:
        event.remove(engine, "before_cursor_execute", before)
    assert res.status_code == 200
    assert len(statements) == 1, statements


def test_post_detail_exposes_category_slug(client, db):
    _seed(db)
    res = client.get("/api/v1/blog/posts/blog-one")
    assert res.status_code == 200
    body = res.json()
    assert body["categorySlug"] == "blog"
    assert body["categoryName"] == "Blog"
