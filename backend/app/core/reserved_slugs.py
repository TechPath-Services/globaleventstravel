"""Single source of truth for reserved top-level slugs on globaleventstravels.com.

Dynamic SEO pages are served at /{slug}, so any slug matching a static route,
route prefix, or system endpoint must be blocked from being created as a SEO page.
"""

RESERVED_SEO_PAGE_SLUGS: frozenset[str] = frozenset(
    {
        "404",
        "about",
        "admin",
        "api",
        "author",
        "blog",
        "brochures",
        "cancellation-refund",
        "contact",
        "expeditions",
        "guides",
        "id",
        "import",
        "index",
        "llms",
        "llms-full",
        "preview",
        "privacy-policy",
        "product",
        "robots",
        "sitemap",
        "sitemap-index",
        "student-discount",
        "tag",
        "terms-of-service",
        "tools",
        "treks",
        "treks-from",
        "wp-content",
    }
)
