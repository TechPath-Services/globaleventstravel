"""Pure-Python Markdown renderer and strict HTML sanitizer for SEO pages.

Zero external runtime dependencies (no bleach/markdown required in production).
"""

from __future__ import annotations

import re
from html import escape
from html.parser import HTMLParser
from typing import List, Optional, Tuple

_ALLOWED_TAGS = frozenset(
    {
        "p",
        "br",
        "hr",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "strong",
        "b",
        "em",
        "i",
        "u",
        "s",
        "code",
        "pre",
        "blockquote",
        "ul",
        "ol",
        "li",
        "a",
        "img",
        "table",
        "thead",
        "tbody",
        "tr",
        "th",
        "td",
        "div",
        "span",
        "figure",
        "figcaption",
        "details",
        "summary",
    }
)

_VOID_TAGS = frozenset({"br", "hr", "img"})
_STRIP_CONTENT_TAGS = frozenset({"script", "style", "iframe", "object", "embed", "noscript"})

_ALLOWED_ATTRS = {
    "a": frozenset({"href", "title", "target", "rel"}),
    "img": frozenset({"src", "alt", "title", "width", "height", "loading"}),
    "th": frozenset({"colspan", "rowspan", "scope"}),
    "td": frozenset({"colspan", "rowspan"}),
    "*": frozenset({"id", "class"}),
}

_BT = chr(96)
_INLINE_CODE_RE = re.compile(_BT + r"([^" + _BT + r"]+)" + _BT)


def _is_safe_url(url: str) -> bool:
    u = (url or "").strip().lower()
    if not u:
        return False
    if u.startswith(("/", "#", "http://", "https://", "mailto:", "tel:")):
        return True
    return False


class _SafeHtmlSanitizer(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._out: List[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        t = tag.lower()
        if t in _STRIP_CONTENT_TAGS:
            self._skip_depth += 1
            return
        if self._skip_depth > 0 or t not in _ALLOWED_TAGS:
            return
        allowed = _ALLOWED_ATTRS.get(t, frozenset()) | _ALLOWED_ATTRS["*"]
        clean_attrs: List[str] = []
        has_target_blank = False
        has_rel = False
        for k, v in attrs:
            key = (k or "").lower()
            if key.startswith("on") or key not in allowed:
                continue
            val = (v or "").strip()
            if key in ("href", "src") and not _is_safe_url(val):
                continue
            if key == "target" and val == "_blank":
                has_target_blank = True
            if key == "rel":
                has_rel = True
            clean_attrs.append(f'{key}="{escape(val, quote=True)}"')
        if t == "a" and has_target_blank and not has_rel:
            clean_attrs.append('rel="noopener noreferrer"')
        attr_str = (" " + " ".join(clean_attrs)) if clean_attrs else ""
        self._out.append(f"<{t}{attr_str}>")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in _STRIP_CONTENT_TAGS:
            if self._skip_depth > 0:
                self._skip_depth -= 1
            return
        if self._skip_depth > 0 or t not in _ALLOWED_TAGS or t in _VOID_TAGS:
            return
        self._out.append(f"</{t}>")

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            return
        self._out.append(escape(data, quote=False))

    def get_html(self) -> str:
        return "".join(self._out).strip()


def sanitize_html(html: Optional[str]) -> Optional[str]:
    if not html or not html.strip():
        return None
    parser = _SafeHtmlSanitizer()
    parser.feed(html)
    parser.close()
    cleaned = parser.get_html()
    return cleaned or None


def _inline_md(text: str) -> str:
    s = escape(text, quote=False)
    s = re.sub(
        r"!\[([^\]]*)\]\(([^)\s]+)\)",
        lambda m: (
            f'<img src="{escape(m.group(2), quote=True)}" alt="{escape(m.group(1), quote=True)}" loading="lazy">'
            if _is_safe_url(m.group(2))
            else escape(m.group(1))
        ),
        s,
    )
    s = re.sub(
        r"\[([^\]]+)\]\(([^)\s]+)\)",
        lambda m: (
            f'<a href="{escape(m.group(2), quote=True)}"'
            + (
                ' target="_blank" rel="noopener noreferrer"'
                if m.group(2).startswith(("http://", "https://"))
                and "globaleventstravels.com" not in m.group(2).lower()
                else ""
            )
            + f">{m.group(1)}</a>"
            if _is_safe_url(m.group(2))
            else m.group(1)
        ),
        s,
    )
    s = _INLINE_CODE_RE.sub(r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"__([^_]+)__", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)
    return s


def markdown_to_html(md: str) -> str:
    """Convert common Markdown (headings, paragraphs, lists, tables, blockquotes) to sanitized HTML."""
    cleaned_md = re.sub(r"<(script|style|iframe)\b[^>]*>.*?</\1>", "", md or "", flags=re.IGNORECASE | re.DOTALL)
    lines = cleaned_md.replace("\r\n", "\n").split("\n")
    out: List[str] = []
    i = 0
    n = len(lines)
    fence = _BT * 3

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        if stripped.startswith(fence):
            i += 1
            code_lines: List[str] = []
            while i < n and not lines[i].strip().startswith(fence):
                code_lines.append(escape(lines[i]))
                i += 1
            if i < n:
                i += 1
            out.append("<pre><code>" + "\n".join(code_lines) + "</code></pre>")
            continue

        hm = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if hm:
            lvl = len(hm.group(1))
            out.append(f"<h{lvl}>{_inline_md(hm.group(2).strip())}</h{lvl}>")
            i += 1
            continue

        if re.match(r"^(-{3,}|\*{3,}|_{3,})$", stripped):
            out.append("<hr>")
            i += 1
            continue

        if (
            "|" in stripped
            and i + 1 < n
            and re.match(r"^\|?[\s:|-]+\|[\s:|-]*$", lines[i + 1].strip())
        ):
            headers = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows: List[List[str]] = []
            while i < n and "|" in lines[i].strip() and lines[i].strip():
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            ths = "".join(f"<th>{_inline_md(h)}</th>" for h in headers)
            trs = "".join(
                "<tr>" + "".join(f"<td>{_inline_md(c)}</td>" for c in row) + "</tr>"
                for row in rows
            )
            out.append(f"<table><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table>")
            continue

        if stripped.startswith(">"):
            bq: List[str] = []
            while i < n and lines[i].strip().startswith(">"):
                bq.append(_inline_md(lines[i].strip().lstrip(">").strip()))
                i += 1
            out.append("<blockquote><p>" + " ".join(bq) + "</p></blockquote>")
            continue

        if re.match(r"^[-*+]\s+", stripped):
            items: List[str] = []
            while i < n and re.match(r"^[-*+]\s+", lines[i].strip()):
                items.append("<li>" + _inline_md(re.sub(r"^[-*+]\s+", "", lines[i].strip())) + "</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue

        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < n and re.match(r"^\d+\.\s+", lines[i].strip()):
                items.append("<li>" + _inline_md(re.sub(r"^\d+\.\s+", "", lines[i].strip())) + "</li>")
                i += 1
            out.append("<ol>" + "".join(items) + "</ol>")
            continue

        para: List[str] = []
        while (
            i < n
            and lines[i].strip()
            and not lines[i].strip().startswith(fence)
            and not re.match(r"^(#{1,6}\s+|[-*+]\s+|\d+\.\s+|>|-{3,}$|\*{3,}$)", lines[i].strip())
        ):
            para.append(_inline_md(lines[i].strip()))
            i += 1
        out.append("<p>" + " ".join(para) + "</p>")

    return sanitize_html("\n".join(out)) or ""
