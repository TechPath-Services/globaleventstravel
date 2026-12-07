"""Shared nullable attribution columns for form submissions."""

from typing import Optional

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column


class AttributionMixin:
    """Campaign parameters from the first touch, plus the page that submitted the form."""

    page_url: Mapped[Optional[str]] = mapped_column(String(2000), nullable=True)
    page_title: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    referrer: Mapped[Optional[str]] = mapped_column(String(2000), nullable=True)
    utm_source: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    utm_medium: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    utm_campaign: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    utm_term: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    utm_content: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    utm_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    gclid: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    fbclid: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    gbraid: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    wbraid: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
