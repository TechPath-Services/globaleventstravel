"""Schema 1.0 body for every public form submission.

Keys stay flat. `fields` is the only nested object, and its values are scalars.
Missing facts are null so a Conwerz mapping can be created once.
"""

from __future__ import annotations

import logging
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional
from urllib.parse import parse_qs, urlparse
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.crud.expedition import expedition_crud
from app.crud.trek import trek_crud
from app.db.models.booking import Booking
from app.db.models.contact import ContactMessage
from app.db.models.lead import Lead
from app.db.models.trek import TrekBatch
from app.services.departures import is_bookable_start, today_in_kolkata

logger = logging.getLogger(__name__)

UTC = ZoneInfo("UTC")
KOLKATA = ZoneInfo("Asia/Kolkata")
SOURCE_SITE = "globaleventstravels.com"

PAYLOAD_KEYS = (
    "schema_version",
    "event_type",
    "form_id",
    "form_name",
    "submitted_at",
    "source_site",
    "source_page_url",
    "source_page_title",
    "source_referrer",
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "utm_id",
    "gclid",
    "fbclid",
    "gbraid",
    "wbraid",
    "ref",
    "contact_name",
    "contact_phone",
    "contact_phone_raw",
    "contact_email",
    "interest_type",
    "interest_slug",
    "interest_name",
    "interest_batch_id",
    "interest_batch_date",
    "interest_group_size",
    "interest_budget",
    "interest_price_inr",
    "message",
    "consent_privacy_notice",
    "consent_newsletter",
    "lead_id",
    "idempotency_key",
    "record_table",
    "record_status",
    "fields",
)

_QUIZ_FIELDS = {
    "experience": "quiz_experience",
    "fitness": "quiz_fitness",
    "days": "quiz_days",
    "moment": "quiz_moment",
    "cold": "quiz_cold",
    "from": "quiz_from",
    "company": "quiz_company",
    "budget": "quiz_budget",
}

_HERO_NOTICE = "Your data is 100% safe. We never share your information."
_SECURE_NOTICE = "100% Safe & Secure"
_WHATSAPP_NOTICE = "We reply on WhatsApp. No spam, ever."

_FORM_NAMES = {
    "hero_form": "Homepage hero itinerary",
    "mobile_sticky": "Mobile itinerary sheet",
    "trek_page": "Trek page itinerary",
    "expedition_page": "Expedition application",
    "student_discount": "Student discount",
    "quiz_winter": "Winter quiz WhatsApp plan",
    "budget_calculator": "Budget calculator quote",
    "contact": "Contact message",
    "booking": "Trek booking",
    "webhook_test": "Webhook test",
}

_SUBJECT_LABELS = {
    "trek-inquiry": "Trek Inquiry",
    "booking": "Booking Question",
    "custom-trek": "Custom Trek Request",
    "feedback": "Feedback",
    "other": "Other",
}


def to_e164(raw: Optional[str]) -> Optional[str]:
    """Normalise a phone to E.164. Indian mobiles default to +91."""
    if raw is None:
        return None
    stripped = str(raw).strip()
    if not stripped:
        return None
    digits = re.sub(r"\D", "", stripped)
    if stripped.startswith("+") and 8 <= len(digits) <= 15:
        return f"+{digits}"
    if len(digits) == 11 and digits.startswith("0") and digits[1] in "6789":
        return "+91" + digits[1:]
    if len(digits) == 12 and digits.startswith("91") and digits[2] in "6789":
        return "+" + digits
    if len(digits) == 10 and digits[0] in "6789":
        return "+91" + digits
    return None


def format_ist(moment: datetime) -> str:
    """Naive datetimes are UTC. Always render with a numeric +05:30 offset."""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    local = moment.astimezone(KOLKATA)
    return local.strftime("%Y-%m-%dT%H:%M:%S+05:30")


def _clean(value: Optional[str], limit: int) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    return text[:limit]


def _form_name(form_id: str, fields: dict) -> str:
    if form_id.startswith("city_"):
        slug_label = form_id.removeprefix("city_").replace("-", " ").title()
        city = fields.get("departure_city") or slug_label
        return f"Trek from {city}"
    return _FORM_NAMES.get(form_id, form_id.replace("_", " ").title())


def _privacy_notice(form_id: str) -> Optional[str]:
    if form_id in {"hero_form", "mobile_sticky"}:
        return _HERO_NOTICE
    if form_id in {"trek_page", "expedition_page"}:
        return _SECURE_NOTICE
    if form_id in {
        "student_discount",
        "quiz_winter",
        "budget_calculator",
    } or form_id.startswith("city_"):
        return _WHATSAPP_NOTICE
    return None


def format_inr(amount: int) -> str:
    """₹ grouping used on the trek page (12,999 / 1,00,000)."""
    sign = "-" if amount < 0 else ""
    digits = str(abs(amount))
    if len(digits) <= 3:
        return f"{sign}₹{digits}"
    head, tail = digits[:-3], digits[-3:]
    groups = []
    while head:
        groups.append(head[-2:])
        head = head[:-2]
    return sign + "₹" + ",".join(reversed(groups)) + "," + tail


@dataclass
class ParsedNotes:
    fields: dict = field(default_factory=dict)
    ref: Optional[str] = None
    budget: Optional[str] = None
    group_size: Optional[int] = None
    batch_id: Optional[int] = None


def parse_notes(notes: Optional[str]) -> ParsedNotes:
    """Pull structured extras out of the free-text notes marketing forms store."""
    parsed = ParsedNotes()
    if not notes or not str(notes).strip():
        return parsed
    text = str(notes).strip()
    for part in [piece.strip() for piece in text.split(" | ") if piece.strip()]:
        lower = part.lower()
        if lower.startswith("college / university:"):
            college = part.split(":", 1)[1].strip()
            if college:
                parsed.fields["college"] = college[:500]
        elif lower.startswith("ref:"):
            token = part.split(":", 1)[1].strip()
            if re.fullmatch(r"[\w-]{1,40}", token):
                parsed.ref = token
                parsed.fields["ref"] = token
        elif lower.startswith("city page:"):
            city = part.split(":", 1)[1].strip()
            if city:
                parsed.fields["departure_city"] = city[:255]
        elif lower.startswith("quiz result:"):
            match = re.match(r"Quiz result:\s*(.+?)\s*\(([^)]+)\)\s*$", part)
            if match:
                parsed.fields["quiz_persona"] = match.group(1).strip()[:255]
        elif lower.startswith("answers:"):
            query = part.split(":", 1)[1].strip()
            for key, value in parse_qs(query, keep_blank_values=False).items():
                target = _QUIZ_FIELDS.get(key)
                raw = value[0] if value else ""
                if target and re.fullmatch(r"[a-z0-9_-]{1,40}", raw):
                    parsed.fields[target] = raw
                    if key == "budget" and raw in {"low", "mid", "any"}:
                        parsed.budget = raw
    marker = "Breakdown:"
    index = text.find(marker)
    if index >= 0:
        summary = text[:index].strip(" |")
        if summary:
            parsed.fields["quote_summary"] = summary[:500]
        url_start = index + len(marker)
        url = text[url_start:].strip()
        url = url.split(" | ", 1)[0].strip()
        amount = re.search(r"about\s*₹\s*([\d,]+)", summary or "")
        if amount:
            parsed.fields["quote_group_total_inr"] = int(amount.group(1).replace(",", ""))
        _apply_breakdown_query(parsed, url)
    return parsed


def _apply_breakdown_query(parsed: ParsedNotes, url: str) -> None:
    query = parse_qs(urlparse(url).query)

    def first(name: str) -> Optional[str]:
        values = query.get(name)
        return values[0] if values else None

    people = first("people")
    if people and people.isdigit() and 1 <= int(people) <= 50:
        parsed.group_size = int(people)
    batch = first("batch")
    if batch and batch.isdigit():
        parsed.batch_id = int(batch)
    students = first("students")
    if students and students.isdigit():
        parsed.fields["students"] = int(students)
    from_city = first("from")
    if from_city and re.fullmatch(r"[a-z0-9-]{1,120}", from_city):
        parsed.fields["from_city"] = from_city
    route = first("route")
    parsed.fields["route_id"] = int(route) if route and route.isdigit() else None
    travel = first("travel")
    parsed.fields["custom_travel_inr"] = int(travel) if travel and travel.isdigit() else None
    nights_before = first("nb")
    if nights_before and nights_before.isdigit():
        parsed.fields["nights_before"] = int(nights_before)
    nights_after = first("na")
    if nights_after and nights_after.isdigit():
        parsed.fields["nights_after"] = int(nights_after)
    hotel = first("hotel")
    if hotel in {"budget", "mid", "comfort"}:
        parsed.fields["hotel"] = hotel
    gear = first("gear")
    parsed.fields["gear"] = gear[:500] if gear else None
    parsed.fields["offloading"] = first("off") == "1"
    parsed.fields["insurance"] = first("ins") == "1"
    buffer = first("buf")
    if buffer and buffer.isdigit():
        parsed.fields["buffer_percent"] = int(buffer)


def _drop_empty(fields: dict) -> dict:
    return {key: value for key, value in fields.items() if value is not None}


def package_price_inr(
    db: Session,
    interest_type: Optional[str],
    slug: Optional[str],
    batch_id: Optional[int] = None,
) -> Optional[int]:
    """Starting package price. Failures become null and never block delivery."""
    try:
        if not slug or slug in {"custom", "other"}:
            return None
        if interest_type == "expedition":
            expedition = expedition_crud.get_by_slug(db, slug)
            if expedition is None or expedition.price is None:
                return None
            return int(round(float(expedition.price)))
        trek = trek_crud.get_by_slug(db, slug)
        if trek is None or trek.price is None:
            return None
        if batch_id is not None:
            batch = db.query(TrekBatch).filter(TrekBatch.id == batch_id).first()
            if batch is not None and batch.trek_id == trek.id:
                amount = batch.price_override if batch.price_override is not None else trek.price
                return int(round(float(amount)))
        today = today_in_kolkata()
        prices = []
        batches = db.query(TrekBatch).filter(TrekBatch.trek_id == trek.id).all()
        for batch in batches:
            if not is_bookable_start(batch.start_date, today, bool(batch.is_active)):
                continue
            if batch.is_sold_out:
                continue
            amount = batch.price_override if batch.price_override is not None else trek.price
            prices.append(int(round(float(amount))))
        if prices:
            return min(prices)
        return int(round(float(trek.price)))
    except Exception as exc:
        logger.warning("form webhook price lookup failed: %s", type(exc).__name__)
        return None


def batch_start_date(db: Session, batch_id: Optional[int]) -> Optional[str]:
    if batch_id is None:
        return None
    try:
        batch = db.query(TrekBatch).filter(TrekBatch.id == batch_id).first()
        if batch is None or batch.start_date is None:
            return None
        return batch.start_date.isoformat()
    except Exception as exc:
        logger.warning("form webhook batch lookup failed: %s", type(exc).__name__)
        return None


def _attribution(row: Any) -> dict:
    return {
        "source_page_url": _clean(getattr(row, "page_url", None), 2000),
        "source_page_title": _clean(getattr(row, "page_title", None), 500),
        "source_referrer": _clean(getattr(row, "referrer", None), 2000),
        "utm_source": _clean(getattr(row, "utm_source", None), 255),
        "utm_medium": _clean(getattr(row, "utm_medium", None), 255),
        "utm_campaign": _clean(getattr(row, "utm_campaign", None), 255),
        "utm_term": _clean(getattr(row, "utm_term", None), 255),
        "utm_content": _clean(getattr(row, "utm_content", None), 255),
        "utm_id": _clean(getattr(row, "utm_id", None), 255),
        "gclid": _clean(getattr(row, "gclid", None), 255),
        "fbclid": _clean(getattr(row, "fbclid", None), 255),
        "gbraid": _clean(getattr(row, "gbraid", None), 255),
        "wbraid": _clean(getattr(row, "wbraid", None), 255),
    }


def _envelope(
    *,
    event_type: str,
    form_id: str,
    form_name: str,
    submitted_at: str,
    attribution: dict,
    ref: Optional[str],
    contact_name: str,
    contact_phone: Optional[str],
    contact_phone_raw: Optional[str],
    contact_email: Optional[str],
    interest_type: Optional[str],
    interest_slug: Optional[str],
    interest_name: Optional[str],
    interest_batch_id: Optional[int],
    interest_batch_date: Optional[str],
    interest_group_size: Optional[int],
    interest_budget: Optional[str],
    interest_price_inr: Optional[int],
    message: Optional[str],
    consent_privacy_notice: Optional[str],
    consent_newsletter: Optional[bool],
    lead_id: str,
    record_table: str,
    record_status: str,
    fields: dict,
) -> dict:
    body = {
        "schema_version": "1.0",
        "event_type": event_type,
        "form_id": form_id[:50],
        "form_name": form_name,
        "submitted_at": submitted_at,
        "source_site": SOURCE_SITE,
        **attribution,
        "ref": _clean(ref, 255),
        "contact_name": contact_name,
        "contact_phone": contact_phone,
        "contact_phone_raw": _clean(contact_phone_raw, 20),
        "contact_email": _clean(contact_email, 255),
        "interest_type": interest_type,
        "interest_slug": _clean(interest_slug, 255),
        "interest_name": _clean(interest_name, 255),
        "interest_batch_id": interest_batch_id,
        "interest_batch_date": interest_batch_date,
        "interest_group_size": interest_group_size,
        "interest_budget": interest_budget,
        "interest_price_inr": interest_price_inr,
        "message": _clean(message, 4000),
        "consent_privacy_notice": consent_privacy_notice,
        "consent_newsletter": consent_newsletter,
        "lead_id": lead_id,
        "idempotency_key": lead_id,
        "record_table": record_table,
        "record_status": record_status,
        "fields": fields,
    }
    missing = [key for key in PAYLOAD_KEYS if key not in body]
    if missing:
        raise RuntimeError(f"webhook payload missing keys: {missing}")
    return body


def _lead_fields(form_id: str, parsed: ParsedNotes) -> dict:
    fields = dict(parsed.fields)
    if form_id.startswith("city_"):
        slug = form_id.removeprefix("city_")
        if slug:
            fields["departure_city_slug"] = slug[:120]
    if form_id in {"hero_form", "mobile_sticky"}:
        fields["variant"] = "minimal"
        fields["preselected_trek_slug"] = None
    return fields


def build_lead_payload(db: Session, lead: Lead) -> dict:
    form_id = (lead.source or "website")[:50]
    parsed = parse_notes(lead.notes)
    fields = _lead_fields(form_id, parsed)
    interest_type = (
        "expedition"
        if form_id == "expedition_page" or lead.interest_type == "expedition"
        else "trek"
    )
    batch_id = parsed.batch_id
    price = package_price_inr(db, interest_type, lead.trek_slug, batch_id)
    if form_id in {"trek_page", "expedition_page"} and price is not None:
        fields["price_display"] = format_inr(price)
    ref = _clean(getattr(lead, "ref", None), 255) or parsed.ref
    if ref and "ref" not in fields and parsed.ref:
        fields["ref"] = parsed.ref
    return _envelope(
        event_type="form_submission",
        form_id=form_id,
        form_name=_form_name(form_id, fields),
        submitted_at=format_ist(lead.created_at),
        attribution=_attribution(lead),
        ref=ref,
        contact_name=lead.name,
        contact_phone=to_e164(lead.whatsapp),
        contact_phone_raw=lead.whatsapp,
        contact_email=lead.email,
        interest_type=interest_type,
        interest_slug=lead.trek_slug,
        interest_name=lead.trek_name,
        interest_batch_id=batch_id,
        interest_batch_date=batch_start_date(db, batch_id),
        interest_group_size=parsed.group_size,
        interest_budget=parsed.budget,
        interest_price_inr=price,
        message=lead.notes,
        consent_privacy_notice=_privacy_notice(form_id),
        consent_newsletter=None,
        lead_id=f"lead:{lead.id}",
        record_table="leads",
        record_status=lead.status or "new",
        fields=fields,
    )


def _contact_interest(db: Session, trek_interest: Optional[str]) -> tuple:
    slug = _clean(trek_interest, 255)
    if not slug or slug == "other":
        return "general", slug, None
    try:
        trek = trek_crud.get_by_slug(db, slug)
        if trek is not None:
            return "trek", slug, trek.name
        expedition = expedition_crud.get_by_slug(db, slug)
        if expedition is not None:
            return "expedition", slug, expedition.name
    except Exception as exc:
        logger.warning("form webhook contact lookup failed: %s", type(exc).__name__)
        return "general", slug, None
    return "general", slug, None


def build_contact_payload(db: Session, message: ContactMessage) -> dict:
    interest_type, slug, name = _contact_interest(db, message.trek_interest)
    fields = {
        "subject": message.subject,
        "subject_label": _SUBJECT_LABELS.get(message.subject, message.subject),
    }
    return _envelope(
        event_type="form_submission",
        form_id="contact",
        form_name=_FORM_NAMES["contact"],
        submitted_at=format_ist(message.created_at),
        attribution=_attribution(message),
        ref=_clean(getattr(message, "ref", None), 255),
        contact_name=message.name,
        contact_phone=to_e164(message.phone),
        contact_phone_raw=message.phone,
        contact_email=message.email,
        interest_type=interest_type,
        interest_slug=slug,
        interest_name=name,
        interest_batch_id=None,
        interest_batch_date=None,
        interest_group_size=None,
        interest_budget=None,
        interest_price_inr=package_price_inr(db, interest_type, slug),
        message=message.message,
        consent_privacy_notice=None,
        consent_newsletter=bool(message.newsletter_subscribe),
        lead_id=f"contact:{message.id}",
        record_table="contact_messages",
        record_status=message.status or "unread",
        fields=fields,
    )


def build_booking_payload(db: Session, booking: Booking) -> dict:
    trek = None
    try:
        trek = trek_crud.get(db, booking.trek_id)
    except Exception as exc:
        logger.warning("form webhook booking lookup failed: %s", type(exc).__name__)
    preferred = (booking.preferred_date or "").strip()
    batch_date = preferred if re.fullmatch(r"\d{4}-\d{2}-\d{2}", preferred) else None
    fields: dict = {"preferred_date": preferred or None}
    if trek is not None:
        fields["trek_id"] = trek.id
    slug = trek.slug if trek is not None else None
    name = trek.name if trek is not None else None
    return _envelope(
        event_type="form_submission",
        form_id="booking",
        form_name=_FORM_NAMES["booking"],
        submitted_at=format_ist(booking.created_at),
        attribution=_attribution(booking),
        ref=_clean(getattr(booking, "ref", None), 255),
        contact_name=booking.name,
        contact_phone=to_e164(booking.phone),
        contact_phone_raw=booking.phone,
        contact_email=booking.email,
        interest_type="trek",
        interest_slug=slug,
        interest_name=name,
        interest_batch_id=None,
        interest_batch_date=batch_date,
        interest_group_size=booking.group_size,
        interest_budget=None,
        interest_price_inr=package_price_inr(db, "trek", slug),
        message=booking.special_requirements,
        consent_privacy_notice=None,
        consent_newsletter=None,
        lead_id=f"booking:{booking.id}",
        record_table="bookings",
        record_status=booking.status or "pending",
        fields=_drop_empty(fields),
    )


def build_test_payload() -> dict:
    """Sample body for the admin Send test button. event_type is test."""
    token = uuid.uuid4().hex
    lead_id = f"test:{token}"
    blank = {
        key: None
        for key in (
            "source_page_url",
            "source_page_title",
            "source_referrer",
            "utm_source",
            "utm_medium",
            "utm_campaign",
            "utm_term",
            "utm_content",
            "utm_id",
            "gclid",
            "fbclid",
            "gbraid",
            "wbraid",
        )
    }
    return _envelope(
        event_type="test",
        form_id="webhook_test",
        form_name=_FORM_NAMES["webhook_test"],
        submitted_at=format_ist(datetime.utcnow()),
        attribution=blank,
        ref=None,
        contact_name="Test Lead",
        contact_phone="+919876543210",
        contact_phone_raw="9876543210",
        contact_email="test@example.com",
        interest_type="trek",
        interest_slug="custom",
        interest_name="Custom Trek / Not Sure",
        interest_batch_id=None,
        interest_batch_date=None,
        interest_group_size=None,
        interest_budget=None,
        interest_price_inr=None,
        message="Webhook connectivity test from Global Events Travels admin.",
        consent_privacy_notice=None,
        consent_newsletter=None,
        lead_id=lead_id,
        record_table="leads",
        record_status="new",
        fields={},
    )
