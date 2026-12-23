"""YAML frontmatter + Markdown parser for Dynamic SEO Page import.

Imported pages ALWAYS default to status="draft" regardless of frontmatter.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import yaml

from app.services.seo_page_render import markdown_to_html
from app.services.seo_page_slug import normalize_slug

_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", re.DOTALL)


class MarkdownImportError(ValueError):
    pass


def _parse_dt(val: Any) -> Optional[str]:
    if not val:
        return None
    if isinstance(val, datetime):
        return val.isoformat()
    s = str(val).strip()
    if not s:
        return None
    if re.match(r"^\d{4}-\d{2}-\d{2}$", s):
        return f"{s}T00:00:00"
    return s


def _normalize_faqs(raw: Any) -> Optional[List[Dict[str, str]]]:
    if not isinstance(raw, list):
        return None
    out: List[Dict[str, str]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        q = str(item.get("question") or item.get("q") or "").strip()
        a = str(item.get("answer") or item.get("a") or "").strip()
        if q and a:
            out.append({"question": q, "answer": a})
    return out or None


def _normalize_howto(raw: Any) -> Optional[List[Dict[str, str]]]:
    if not isinstance(raw, list):
        return None
    out: List[Dict[str, str]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        step = str(item.get("step") or item.get("name") or "").strip()
        text = str(item.get("text") or item.get("detail") or "").strip()
        if step and text:
            out.append({"step": step, "text": text})
    return out or None


def _extract_first_h1(md_body: str) -> Tuple[Optional[str], str]:
    lines = md_body.replace("\r\n", "\n").split("\n")
    for idx, line in enumerate(lines):
        m = re.match(r"^#\s+(.+)$", line.strip())
        if m:
            h1 = m.group(1).strip()
            rest = "\n".join(lines[:idx] + lines[idx + 1 :]).strip()
            return h1, rest
    return None, md_body.strip()


def parse_markdown_seo_page(raw_markdown: str) -> Dict[str, Any]:
    """Parse a Markdown document with YAML frontmatter into SeoPage fields + warnings/errors."""
    text = (raw_markdown or "").lstrip("\ufeff").strip()
    if not text:
        raise MarkdownImportError("Markdown content is empty.")

    fm: Dict[str, Any] = {}
    body_md = text
    m = _FRONTMATTER_RE.match(text)
    if m:
        try:
            loaded = yaml.safe_load(m.group(1))
            if isinstance(loaded, dict):
                fm = loaded
        except yaml.YAMLError as exc:
            raise MarkdownImportError(f"Invalid YAML frontmatter: {exc}") from exc
        body_md = m.group(2).strip()

    body_h1, cleaned_md = _extract_first_h1(body_md)
    body_html = markdown_to_html(cleaned_md) if cleaned_md else None

    warnings: List[str] = []
    errors: List[str] = []

    title = str(fm.get("title") or body_h1 or "").strip()
    if not title:
        errors.append("Missing required 'title' (in frontmatter or a leading # H1).")

    raw_slug = str(fm.get("slug") or "").strip()
    slug = normalize_slug(raw_slug or title)
    if not slug:
        errors.append("Could not derive a valid slug.")

    if str(fm.get("status") or "").strip().lower() == "published":
        warnings.append("Frontmatter status 'published' was ignored — imports always start as draft.")

    notes_parts: List[str] = []
    if fm.get("notes"):
        notes_parts.append(str(fm["notes"]).strip())
    if fm.get("image_prompt"):
        notes_parts.append("Image prompt: " + str(fm["image_prompt"]).strip())

    page_type = str(fm.get("page_type") or "collection").strip().lower()
    if page_type not in {"collection", "season_month", "region", "budget", "difficulty", "city_hub", "custom"}:
        warnings.append(f"Unknown page_type '{page_type}' defaulted to 'collection'.")
        page_type = "collection"

    schema_type = str(fm.get("schema_type") or "CollectionPage").strip()
    if schema_type not in {"CollectionPage", "WebPage", "Article"}:
        warnings.append(f"Unknown schema_type '{schema_type}' defaulted to 'CollectionPage'.")
        schema_type = "CollectionPage"

    trek_filter = fm.get("trek_filter") if isinstance(fm.get("trek_filter"), dict) else None
    pinned_ids = fm.get("pinned_trek_ids") if isinstance(fm.get("pinned_trek_ids"), list) else None
    excluded_ids = fm.get("excluded_trek_ids") if isinstance(fm.get("excluded_trek_ids"), list) else None

    fields: Dict[str, Any] = {
        "title": title,
        "slug": slug,
        "page_type": page_type,
        "h1": str(fm.get("h1") or body_h1 or title).strip() or None,
        "subtitle": str(fm.get("subtitle") or fm.get("excerpt") or "").strip() or None,
        "hero_image": str(fm.get("hero_image") or fm.get("featured_image") or "").strip() or None,
        "hero_image_alt": str(fm.get("hero_image_alt") or fm.get("featured_image_alt") or "").strip() or None,
        "answer_summary": str(fm.get("answer_summary") or "").strip() or None,
        "intro_html": markdown_to_html(str(fm["intro"])) if fm.get("intro") else None,
        "body_html": body_html,
        "howto": _normalize_howto(fm.get("howto")),
        "trek_filter": trek_filter,
        "pinned_trek_ids": [int(x) for x in pinned_ids] if pinned_ids else None,
        "excluded_trek_ids": [int(x) for x in excluded_ids] if excluded_ids else None,
        "min_treks": int(fm.get("min_treks", 3)) if fm.get("min_treks") is not None else 3,
        "faqs": _normalize_faqs(fm.get("faqs") or fm.get("faq")),
        "related_links": fm.get("related_links") if isinstance(fm.get("related_links"), list) else None,
        "meta_title": str(fm.get("meta_title") or "").strip() or None,
        "meta_description": str(fm.get("meta_description") or "").strip() or None,
        "focus_keyword": str(fm.get("focus_keyword") or "").strip() or None,
        "canonical_url": str(fm.get("canonical_url") or "").strip() or None,
        "og_image": str(fm.get("og_image") or "").strip() or None,
        "noindex": bool(fm.get("noindex", False)),
        "schema_type": schema_type,
        "status": "draft",
        "published_at": _parse_dt(fm.get("published_at")),
        "last_reviewed_at": _parse_dt(fm.get("last_reviewed_at")),
        "notes": "\n\n".join(notes_parts) or None,
    }

    return {"fields": fields, "warnings": warnings, "errors": errors}
