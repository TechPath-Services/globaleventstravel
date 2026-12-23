"""SEO / AEO score engine for Global Events Dynamic SEO Pages.

17 checks totaling 100 points (TechPath's 16 checks + Global Events' min_treks check).
Under 70 produces a warning, but saving is still allowed.
"""

from __future__ import annotations

import re
from html import unescape
from typing import Any, List, Mapping
from urllib.parse import urlparse

from app.models.seo_page import SeoCheckItem, SeoReportResponse

SITE_HOSTS = {"globaleventstravels.com", "www.globaleventstravels.com"}

_TAG = re.compile(r"<[^>]+>")
_HREF = re.compile(r"""href\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
_IMG = re.compile(r"<img\b[^>]*>", re.IGNORECASE)
_ALT = re.compile(r"""alt\s*=\s*["']([^"']*)["']""", re.IGNORECASE)
_H1 = re.compile(r"<h1\b[^>]*>(.*?)</h1>", re.IGNORECASE | re.DOTALL)
_WS = re.compile(r"\s+")


def plain_text(html: str) -> str:
    text = _TAG.sub(" ", html or "")
    return _WS.sub(" ", unescape(text)).strip()


def _words(text: str) -> List[str]:
    return [w for w in text.split(" ") if w]


def _contains(haystack: str, keyword: str) -> bool:
    needle = (keyword or "").strip().lower()
    return bool(needle) and needle in (haystack or "").lower()


def _is_internal(href: str) -> bool:
    host = (urlparse(href).hostname or "").lower()
    return host in SITE_HOSTS


def _link_counts(html: str) -> tuple[int, int]:
    internal = 0
    external = 0
    for href in _HREF.findall(html or ""):
        val = href.strip()
        low = val.lower()
        if not val or low.startswith(("#", "mailto:", "tel:")):
            continue
        if val.startswith("/") or (low.startswith("http") and _is_internal(val)):
            internal += 1
        elif low.startswith(("http://", "https://")):
            external += 1
    return internal, external


def _images_missing_alt(html: str) -> int:
    missing = 0
    for tag in _IMG.findall(html or ""):
        m = _ALT.search(tag)
        if not m or not m.group(1).strip():
            missing += 1
    return missing


def _absolute_http(url: str) -> bool:
    p = urlparse(url)
    return p.scheme in {"http", "https"} and bool(p.netloc)


def _faq_count(faqs: Any) -> int:
    if not isinstance(faqs, list):
        return 0
    count = 0
    for item in faqs:
        if not isinstance(item, dict):
            continue
        q = str(item.get("question") or item.get("q") or "").strip()
        a = str(item.get("answer") or item.get("a") or "").strip()
        if q and a:
            count += 1
    return count


def _check(id_: str, label: str, passed: bool, max_points: int, detail: str) -> SeoCheckItem:
    return SeoCheckItem(
        id=id_,
        label=label,
        passed=passed,
        points=max_points if passed else 0,
        max_points=max_points,
        detail=detail,
    )


def score_seo_page(
    data: Mapping[str, Any],
    *,
    matching_treks_count: int = 0,
) -> SeoReportResponse:
    """Compute a 0-100 SEO/GEO score for a dynamic SEO page."""
    title = str(data.get("title") or "").strip()
    h1 = str(data.get("h1") or "").strip() or title
    meta_title = str(data.get("meta_title") or "").strip() or title
    meta_desc = str(data.get("meta_description") or "").strip()
    keyword = str(data.get("focus_keyword") or "").strip()
    answer_summary = str(data.get("answer_summary") or "").strip()
    intro_html = str(data.get("intro_html") or "")
    body_html = str(data.get("body_html") or "")
    combined_html = f"{intro_html}\n{body_html}".strip()
    canonical = str(data.get("canonical_url") or "").strip()
    hero_image = str(data.get("hero_image") or "").strip()
    hero_alt = str(data.get("hero_image_alt") or "").strip()
    og_image = str(data.get("og_image") or "").strip() or hero_image
    page_type = str(data.get("page_type") or "collection").strip()
    min_treks = int(data.get("min_treks") if data.get("min_treks") is not None else 3)

    body_h1s = [plain_text(m) for m in _H1.findall(combined_html)]
    single_h1 = len(body_h1s) == 0 and bool(h1)
    if len(body_h1s) == 0:
        h1_detail = "Hero H1 is the single page H1."
    else:
        h1_detail = f"Body HTML contains {len(body_h1s)} <h1> tag(s); keep H1 only in the Hero H1 field."

    words = _words(plain_text(combined_html))
    word_count = len(words)
    first_100 = " ".join(words[:100])
    summary_words = len(_words(answer_summary))
    internal_links, external_links = _link_counts(combined_html)
    related = data.get("related_links") or []
    if isinstance(related, list):
        internal_links += sum(
            1 for r in related if isinstance(r, dict) and str(r.get("url") or "").startswith("/")
        )
    missing_alts = _images_missing_alt(combined_html) + (1 if hero_image and not hero_alt else 0)
    faqs = _faq_count(data.get("faqs"))

    canonical_ok = (not canonical) or _absolute_http(canonical)
    canonical_detail = (
        "Default canonical https://globaleventstravels.com/{slug} will be used."
        if not canonical
        else ("Canonical URL is valid." if canonical_ok else "Canonical URL must be an absolute http(s) URL.")
    )

    treks_ok = page_type == "custom" or matching_treks_count >= min_treks
    treks_detail = (
        "Custom page type does not require matched treks."
        if page_type == "custom"
        else f"{matching_treks_count} published trek(s) matched (minimum {min_treks})."
    )

    has_date = bool(data.get("last_reviewed_at") or data.get("published_at") or data.get("updated_at"))
    kw_missing = "Add a focus keyword." if not keyword else ""

    checks: List[SeoCheckItem] = [
        _check(
            "title_length",
            "Meta title is 30-60 characters",
            30 <= len(meta_title) <= 60,
            6,
            f"Meta title is {len(meta_title)} characters.",
        ),
        _check(
            "meta_length",
            "Meta description is 120-160 characters",
            120 <= len(meta_desc) <= 160,
            6,
            f"Meta description is {len(meta_desc)} characters.",
        ),
        _check("single_h1", "Exactly one H1", single_h1, 6, h1_detail),
        _check(
            "keyword_title",
            "Focus keyword in SEO title",
            _contains(meta_title, keyword),
            6,
            kw_missing or "Checked meta title / page title.",
        ),
        _check(
            "keyword_h1",
            "Focus keyword in H1",
            _contains(h1, keyword),
            6,
            kw_missing or "Checked H1 heading.",
        ),
        _check(
            "keyword_intro",
            "Focus keyword in first 100 words",
            _contains(first_100, keyword) or _contains(answer_summary, keyword),
            6,
            kw_missing or "Checked first 100 words and answer summary.",
        ),
        _check(
            "keyword_meta",
            "Focus keyword in meta description",
            _contains(meta_desc, keyword),
            5,
            kw_missing or "Checked meta description.",
        ),
        _check(
            "internal_links",
            "At least 2 internal links",
            internal_links >= 2,
            6,
            f"Found {internal_links} internal link(s).",
        ),
        _check(
            "external_links",
            "At least 1 external reference link",
            external_links >= 1,
            3,
            f"Found {external_links} external link(s).",
        ),
        _check(
            "image_alt",
            "Alt text on hero and body images",
            missing_alts == 0,
            6,
            "All images have alt text." if missing_alts == 0 else f"{missing_alts} image(s) missing alt text.",
        ),
        _check(
            "answer_summary",
            "Answer summary is 40-60 words",
            40 <= summary_words <= 60,
            7,
            f"Answer summary is {summary_words} words.",
        ),
        _check(
            "faq_count",
            "At least 3 FAQs",
            faqs >= 3,
            7,
            f"Found {faqs} complete FAQ(s).",
        ),
        _check(
            "word_count",
            "At least 600 words of body copy",
            word_count >= 600,
            7,
            f"Body has {word_count} words.",
        ),
        _check("canonical", "Valid canonical URL", canonical_ok, 4, canonical_detail),
        _check(
            "og_image",
            "Open Graph / Hero image set",
            bool(og_image),
            5,
            "OG/Hero image is set." if og_image else "Add a hero image or OG image.",
        ),
        _check(
            "freshness_date",
            "Review or publish date present",
            has_date,
            4,
            "Date is set." if has_date else "Set Last Reviewed or Publish date.",
        ),
        _check(
            "min_treks",
            f"At least {min_treks} matching treks",
            treks_ok,
            10,
            treks_detail,
        ),
    ]

    score = sum(c.points for c in checks)
    return SeoReportResponse(
        score=score,
        passed=score >= 70,
        warning=None if score >= 70 else "SEO score is under 70. You can still save this page.",
        checks=checks,
    )
