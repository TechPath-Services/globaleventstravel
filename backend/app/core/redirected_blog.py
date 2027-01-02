"""Thin deal posts that 301 on the public site.

Keep this tuple in sync with REDIRECTED_BLOG_SLUGS in
frontend/src/lib/seo/redirects.ts. The posts stay in the database; public
lists omit them so pagination and related-guide queries are not filled by
URLs the site redirects.
"""

REDIRECTED_BLOG_SLUGS = (
    "unbelievable-kedarkantha-trek-deals-you-cant-resist",
    "book-your-ultimate-winter-escape-kedarkantha-trek-discounts",
    "ready-for-adventure-kedarkantha-trek-packages-on-sale-now",
    "score-big-savings-on-kedarkantha-trek-gear-today",
    "last-minute-kedarkantha-booking-tips-tricks",
    "kedarkantha-trek-made-affordable-best-budget-options",
    "discover-hidden-discounts-on-kedarkantha-trek-tours",
    "exclusive-offers-on-guided-kedarkantha-expeditions",
    "secure-your-spot-highest-rated-kedarkantha-trek-packages",
    "book-kedarkantha-trek-now-and-receive-surprise-perks",
    "ultimate-kedarkantha-trek-bundle-deals-just-for-you",
    "kedarkantha-trekking-essentials-buy-now-save-big",
)

# Overlapping posts merged into a surviving guide (2 January 2027).
MERGED_BLOG_SLUGS = (
    "book-your-dream-kheerganga-trek-insider-secrets-to-save-big",
    "discover-the-best-times-to-buy-kasol-kheerganga-trek-packages-for-huge-savings",
    "how-to-book-the-most-affordable-kasol-kheerganga-trek-package-insider-tips",
    "kheerganga-masterclass-score-these-trek-discounts-before-theyre-gone",
    "kheerganga-trek-on-a-budget-10-deals-you-need-to-grab-today",
    "limited-time-offer-best-kheerganga-trek-packages-you-shouldnt-miss",
    "the-secret-to-finding-hidden-discounts-on-kasol-kheerganga-trek-deals",
    "why-booking-your-kasol-kheerganga-trek-now-could-save-you-money",
    "the-surprising-truth-about-trekking-packages-what-to-look-for-on-your-kasol-kheerganga-trip",
    "the-ultimate-comparison-guide-choose-the-perfect-kasol-kheerganga-trek-option",
    "beat-the-rush-how-to-secure-your-spot-on-the-kasol-kheerganga-trail-today",
    "kasol-kheerganga-trek-how-to-skip-the-crowds-with-our-top-booking-strategies",
    "ready-to-trek-dont-forget-these-crucial-kasol-kheerganga-bookings-steps",
    "get-ready-for-an-epic-journey-essential-guide-to-kheerganga-trek-tours",
    "transform-your-weekend-with-an-insane-kheerganga-trek-adventure",
    "unlock-the-ultimate-hiking-experience-with-these-kheerganga-lodging-tips",
    "find-the-best-deals-on-kheerganga-trekking-gear",
    "kheerganga-trek-7-secret-packing-hacks-you-cant-forget",
    "unlock-the-ultimate-kasol-kheerganga-trek-gear-checklist-you-didnt-know-you-needed",
    "essential-tips-for-high-bmi-explorers",
    "best-summer-treks-india-2025",
)

ALL_REDIRECTED_BLOG_SLUGS = REDIRECTED_BLOG_SLUGS + MERGED_BLOG_SLUGS
