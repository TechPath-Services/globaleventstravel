"""Optional attribution fields accepted on public form creates.

Blank strings become null. Over-long values are clipped so a long URL cannot
reject a lead that would otherwise save.
"""

from typing import Optional

from pydantic import BaseModel, field_validator

_LIMITS = {
    "page_url": 2000,
    "page_title": 500,
    "referrer": 2000,
    "utm_source": 255,
    "utm_medium": 255,
    "utm_campaign": 255,
    "utm_term": 255,
    "utm_content": 255,
    "utm_id": 255,
    "gclid": 255,
    "fbclid": 255,
    "gbraid": 255,
    "wbraid": 255,
    "ref": 255,
}


def _clip(value: object, limit: int) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    return text[:limit]


class AttributionIn(BaseModel):
    """First-touch campaign data and the page that submitted the form."""

    page_url: Optional[str] = None
    page_title: Optional[str] = None
    referrer: Optional[str] = None
    utm_source: Optional[str] = None
    utm_medium: Optional[str] = None
    utm_campaign: Optional[str] = None
    utm_term: Optional[str] = None
    utm_content: Optional[str] = None
    utm_id: Optional[str] = None
    gclid: Optional[str] = None
    fbclid: Optional[str] = None
    gbraid: Optional[str] = None
    wbraid: Optional[str] = None
    ref: Optional[str] = None

    @field_validator(*_LIMITS.keys(), mode="before")
    @classmethod
    def clip_attribution(cls, value: object, info) -> Optional[str]:
        return _clip(value, _LIMITS[info.field_name])
