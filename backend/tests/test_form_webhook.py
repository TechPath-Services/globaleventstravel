"""Form webhook payload, retries, and admin settings. Never calls a production URL."""

import json
import threading
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx
import pytest

from app.db.models.expedition import Expedition
from app.db.models.form_webhook import FormWebhookDelivery
from app.services.form_webhook.delivery import enqueue, process_due_deliveries
from app.services.form_webhook.payload import (
    PAYLOAD_KEYS,
    build_booking_payload,
    build_contact_payload,
    build_lead_payload,
    format_ist,
    parse_notes,
    to_e164,
)


def test_phone_defaults_to_india_and_keeps_explicit_country():
    assert to_e164("9876543210") == "+919876543210"
    assert to_e164("09876543210") == "+919876543210"
    assert to_e164("919876543210") == "+919876543210"
    assert to_e164("+1 415 555 2671") == "+14155552671"
    assert to_e164("12345") is None
    assert to_e164(None) is None


def test_submitted_at_is_ist():
    assert format_ist(datetime(2026, 12, 7, 15, 15, 0)) == "2026-12-07T20:45:00+05:30"


def test_parse_notes_for_each_marketing_form():
    student = parse_notes("College / university: St Stephen's College | ref: campus-ambassador")
    assert student.fields["college"] == "St Stephen's College"
    assert student.ref == "campus-ambassador"

    quiz = parse_notes(
        "Quiz result: The Kedarkantha Trekker (kedarkantha) | "
        "answers: experience=none&fitness=medium&days=week&moment=snow_walk"
        "&cold=cold&from=delhi&company=friends&budget=mid"
    )
    assert quiz.fields["quiz_persona"] == "The Kedarkantha Trekker"
    assert quiz.fields["quiz_budget"] == "mid"
    assert quiz.budget == "mid"
    assert quiz.fields["quiz_from"] == "delhi"

    city = parse_notes("City page: Delhi")
    assert city.fields["departure_city"] == "Delhi"

    calc = parse_notes(
        "Kedarkantha Trek for 2 people: about ₹32,000 all-in (₹16,000 per person). "
        "Breakdown: https://globaleventstravels.com/tools/trek-budget-calculator"
        "?trek=kedarkantha&batch=88&people=2&from=delhi&hotel=mid&nb=1&na=0&buf=10"
    )
    assert calc.group_size == 2
    assert calc.batch_id == 88
    assert calc.fields["quote_group_total_inr"] == 32000
    assert calc.fields["from_city"] == "delhi"
    assert calc.fields["hotel"] == "mid"
    assert calc.fields["offloading"] is False


def _lead(db, **overrides):
    from app.db.models.lead import Lead

    data = dict(
        name="Asha Rao",
        email="asha@example.com",
        whatsapp="9876543210",
        trek_slug="kedarkantha",
        trek_name="Kedarkantha Trek",
        source="trek_page",
        status="new",
        page_url="https://globaleventstravels.com/treks/kedarkantha",
        page_title="Kedarkantha Trek",
        referrer="https://www.google.com/",
        utm_source="google",
        utm_medium="cpc",
        utm_campaign="winter",
        utm_term="kedarkantha",
        utm_content="ad",
        utm_id="cmp-1",
        gclid="g-1",
        fbclid="f-1",
        gbraid="gb-1",
        wbraid="wb-1",
        ref="campus",
    )
    data.update(overrides)
    lead = Lead(**data)
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return lead


def test_lead_payloads_cover_each_form(db, make_trek, make_batch):
    trek = make_trek("kedarkantha", price=14999)
    make_batch(trek, 20, price_override=12999)
    make_batch(trek, 40, price_override=15999)

    trek_lead = _lead(db)
    body = build_lead_payload(db, trek_lead)
    assert set(body) == set(PAYLOAD_KEYS)
    assert body["form_id"] == "trek_page"
    assert body["interest_type"] == "trek"
    assert body["interest_price_inr"] == 12999
    assert body["contact_phone"] == "+919876543210"
    assert body["contact_phone_raw"] == "9876543210"
    assert body["utm_source"] == "google"
    assert body["gclid"] == "g-1"
    assert body["source_page_url"].endswith("/treks/kedarkantha")
    assert body["lead_id"] == body["idempotency_key"] == f"lead:{trek_lead.id}"
    assert body["fields"]["price_display"] == "₹12,999"
    assert body["consent_newsletter"] is None

    hero = _lead(
        db, source="hero_form", email=None, trek_slug="custom", trek_name="Custom Trek / Not Sure"
    )
    hero_body = build_lead_payload(db, hero)
    assert hero_body["contact_email"] is None
    assert hero_body["interest_price_inr"] is None
    assert hero_body["fields"]["variant"] == "minimal"
    assert hero_body["form_name"] == "Homepage hero itinerary"

    sticky = _lead(db, source="mobile_sticky")
    assert build_lead_payload(db, sticky)["form_id"] == "mobile_sticky"

    expedition = Expedition(
        name="Black Peak Expedition",
        slug="black-peak-expedition",
        difficulty="extreme",
        duration=12,
        summit_altitude=6387,
        base_altitude=3000,
        location="Gangotri",
        region="Uttarakhand",
        description="A high peak",
        short_description="High peak",
        highlights=["summit"],
        requirements={"experience": "advanced"},
        equipment={"provided": [], "personal": []},
        price=45000,
        group_size_min=2,
        group_size_max=8,
        season=["May"],
        image="/images/black-peak.jpg",
        status="published",
    )
    db.add(expedition)
    db.commit()
    exp_lead = _lead(
        db,
        source="expedition_page",
        trek_slug="black-peak-expedition",
        trek_name="Black Peak Expedition",
        interest_type="trek",
    )
    exp_body = build_lead_payload(db, exp_lead)
    assert exp_body["interest_type"] == "expedition"
    assert exp_body["interest_price_inr"] == 45000

    student = _lead(
        db,
        source="student_discount",
        notes="College / university: St Stephen's College | ref: campus-ambassador",
        ref=None,
    )
    student_body = build_lead_payload(db, student)
    assert student_body["fields"]["college"] == "St Stephen's College"
    assert student_body["ref"] == "campus-ambassador"
    assert student_body["message"].startswith("College / university:")

    quiz = _lead(
        db,
        source="quiz_winter",
        notes=(
            "Quiz result: The Kedarkantha Trekker (kedarkantha) | "
            "answers: experience=none&budget=mid&company=friends"
        ),
    )
    quiz_body = build_lead_payload(db, quiz)
    assert quiz_body["interest_budget"] == "mid"
    assert quiz_body["fields"]["quiz_company"] == "friends"
    assert quiz_body["fields"]["quiz_persona"] == "The Kedarkantha Trekker"

    city = _lead(
        db,
        source="city_delhi",
        notes="City page: Delhi",
        trek_slug="custom",
        trek_name="Not sure yet",
    )
    city_body = build_lead_payload(db, city)
    assert city_body["form_name"] == "Trek from Delhi"
    assert city_body["fields"]["departure_city_slug"] == "delhi"

    batch = make_batch(trek, 30, price_override=11111)
    calc = _lead(
        db,
        source="budget_calculator",
        notes=(
            "Kedarkantha Trek for 2 people: about ₹32,000 all-in (₹16,000 per person). "
            f"Breakdown: https://globaleventstravels.com/tools/trek-budget-calculator"
            f"?trek=kedarkantha&batch={batch.id}&people=2&hotel=mid&nb=1&na=0&buf=10"
        ),
    )
    calc_body = build_lead_payload(db, calc)
    assert calc_body["interest_group_size"] == 2
    assert calc_body["interest_batch_id"] == batch.id
    assert calc_body["interest_batch_date"] == batch.start_date.isoformat()
    assert calc_body["interest_price_inr"] == 11111
    assert calc_body["fields"]["quote_group_total_inr"] == 32000


def test_contact_and_booking_payloads(db, make_trek, client):
    from app.db.models.contact import ContactMessage

    trek = make_trek("valley-of-flowers-trek", name="Valley of Flowers Trek", price=9999)
    message = ContactMessage(
        name="Priya Natarajan",
        email="priya@example.com",
        phone="9840001122",
        subject="trek-inquiry",
        trek_interest="valley-of-flowers-trek",
        message="We are two people hoping to come in July.",
        newsletter_subscribe=True,
        status="unread",
        utm_source="newsletter",
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    contact = build_contact_payload(db, message)
    assert set(contact) == set(PAYLOAD_KEYS)
    assert contact["form_id"] == "contact"
    assert contact["contact_phone"] == "+919840001122"
    assert contact["interest_name"] == "Valley of Flowers Trek"
    assert contact["interest_price_inr"] == 9999
    assert contact["consent_newsletter"] is True
    assert contact["fields"]["subject_label"] == "Trek Inquiry"
    assert contact["lead_id"] == f"contact:{message.id}"
    assert contact["utm_source"] == "newsletter"

    general = ContactMessage(
        name="Priya Natarajan",
        email="priya@example.com",
        phone=None,
        subject="feedback",
        trek_interest="other",
        message="Loved the last trek with the team.",
        newsletter_subscribe=False,
    )
    db.add(general)
    db.commit()
    db.refresh(general)
    other = build_contact_payload(db, general)
    assert other["contact_phone"] is None
    assert other["interest_type"] == "general"
    assert other["interest_slug"] == "other"

    created = client.post(
        "/api/v1/bookings",
        json={
            "trek_id": trek.id,
            "name": "Arjun Nair",
            "email": "arjun@example.com",
            "phone": "9876512345",
            "group_size": 4,
            "preferred_date": "2026-12-20",
            "special_requirements": "Lower bunk",
            "utm_source": "direct",
            "page_url": "https://globaleventstravels.com/treks/valley-of-flowers-trek",
        },
    )
    assert created.status_code == 201, created.text
    from app.db.models.booking import Booking

    booking = db.query(Booking).filter(Booking.id == created.json()["id"]).one()
    # The request session committed the booking; this session may need a refresh.
    db.refresh(booking)
    payload = build_booking_payload(db, booking)
    assert payload["form_id"] == "booking"
    assert payload["interest_group_size"] == 4
    assert payload["interest_batch_date"] == "2026-12-20"
    assert payload["contact_phone"] == "+919876512345"
    assert payload["utm_source"] == "direct"
    assert payload["message"] == "Lower bunk"
    assert payload["record_table"] == "bookings"


def _enable(client, admin_headers, url, secret="s3cret", enabled=True):
    res = client.put(
        "/api/v1/form-webhook",
        json={"url": url, "enabled": enabled, "secret": secret},
        headers=admin_headers,
    )
    assert res.status_code == 200, res.text
    return res.json()


def test_admin_settings_hide_secret_and_reject_plain_http(client, admin_headers):
    assert client.get("/api/v1/form-webhook").status_code == 401
    assert client.put("/api/v1/form-webhook", json={"enabled": True}).status_code == 401

    bad = client.put(
        "/api/v1/form-webhook",
        json={"url": "http://example.com/hook", "enabled": True},
        headers=admin_headers,
    )
    assert bad.status_code == 422

    saved = _enable(
        client, admin_headers, "https://hooks.example.com/flow", secret="super-secret-value"
    )
    assert saved["secret_configured"] is True
    assert "super-secret-value" not in json.dumps(saved)
    assert saved["url"] == "https://hooks.example.com/flow"

    public = client.get("/api/v1/site-settings").json()
    public_text = json.dumps(public)
    assert "super-secret-value" not in public_text
    assert "hooks.example.com" not in public_text
    assert "form_webhook" not in public

    kept = client.put(
        "/api/v1/form-webhook",
        json={"enabled": True},
        headers=admin_headers,
    )
    assert kept.status_code == 200
    assert kept.json()["secret_configured"] is True

    cleared = client.put(
        "/api/v1/form-webhook",
        json={"secret": ""},
        headers=admin_headers,
    )
    assert cleared.json()["secret_configured"] is False

    loopback = client.put(
        "/api/v1/form-webhook",
        json={"url": "http://127.0.0.1:9/hook", "enabled": False},
        headers=admin_headers,
    )
    assert loopback.status_code == 200, loopback.text


def test_retry_schedule_and_non_retryable_status(db, admin_headers, client):
    _enable(client, admin_headers, "https://hooks.example.test/flow", secret="s3cret")
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["idempotency-key"] == "lead:retry"
        assert request.headers["x-webhook-secret"] == "s3cret"
        calls["n"] += 1
        if calls["n"] < 3:
            return httpx.Response(503)
        return httpx.Response(204)

    payload = {
        "idempotency_key": "lead:retry",
        "form_id": "trek_page",
        "event_type": "form_submission",
        "contact_phone": "+919876543210",
    }
    assert enqueue(db, payload) is True
    start = datetime(2026, 12, 7, 15, 0, 0)
    queued = db.query(FormWebhookDelivery).filter_by(idempotency_key="lead:retry").one()
    queued.next_attempt_at = start
    db.commit()
    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as http:
        assert process_due_deliveries(db, client=http, now=start) == 1
        row = db.query(FormWebhookDelivery).filter_by(idempotency_key="lead:retry").one()
        db.refresh(row)
        assert row.attempts == 1
        assert row.status == "pending"
        assert row.last_status_code == 503
        assert row.next_attempt_at == start + timedelta(seconds=60)
        assert "9876543210" not in (row.last_error or "")

        assert process_due_deliveries(db, client=http, now=start + timedelta(seconds=59)) == 0
        assert process_due_deliveries(db, client=http, now=start + timedelta(seconds=60)) == 1
        db.refresh(row)
        assert row.attempts == 2
        assert row.next_attempt_at == start + timedelta(seconds=60) + timedelta(seconds=300)

        assert process_due_deliveries(db, client=http, now=row.next_attempt_at) == 1
        db.refresh(row)
        assert row.status == "delivered"
        assert row.last_status_code == 204
        assert calls["n"] == 3

    def reject(request: httpx.Request) -> httpx.Response:
        return httpx.Response(422)

    payload["idempotency_key"] = "lead:bad"
    assert enqueue(db, payload) is True
    bad_row = db.query(FormWebhookDelivery).filter_by(idempotency_key="lead:bad").one()
    bad_row.next_attempt_at = start
    db.commit()
    with httpx.Client(transport=httpx.MockTransport(reject)) as http:
        process_due_deliveries(db, client=http, now=start)
    bad = db.query(FormWebhookDelivery).filter_by(idempotency_key="lead:bad").one()
    assert bad.status == "failed"
    assert bad.attempts == 1
    assert bad.last_error == "HTTP 422"

    def down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down")

    payload["idempotency_key"] = "lead:down"
    enqueue(db, payload)
    down_row = db.query(FormWebhookDelivery).filter_by(idempotency_key="lead:down").one()
    down_row.next_attempt_at = start
    db.commit()
    with httpx.Client(transport=httpx.MockTransport(down)) as http:
        process_due_deliveries(db, client=http, now=start)
    offline = db.query(FormWebhookDelivery).filter_by(idempotency_key="lead:down").one()
    assert offline.status == "pending"
    assert offline.last_error == "connection_error"
    assert offline.attempts == 1


class _Recorder(BaseHTTPRequestHandler):
    received = []

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length)
        _Recorder.received.append(
            {
                "path": self.path,
                "idempotency": self.headers.get("Idempotency-Key"),
                "secret": self.headers.get("X-Webhook-Secret"),
                "body": json.loads(raw.decode()),
            }
        )
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, fmt, *args):
        return


@pytest.fixture()
def mock_receiver():
    _Recorder.received = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Recorder)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address
    try:
        yield f"http://{host}:{port}/hook", _Recorder.received
    finally:
        server.shutdown()
        server.server_close()


def test_submit_reaches_mock_and_still_succeeds_when_it_is_down(
    client, admin_headers, mock_receiver
):
    url, received = mock_receiver
    _enable(client, admin_headers, url, secret="local-secret")

    lead = {
        "name": "Asha Rao",
        "whatsapp": "9876543210",
        "email": "asha@example.com",
        "trek_slug": "custom",
        "trek_name": "Custom Trek / Not Sure",
        "source": "hero_form",
        "page_url": "https://globaleventstravels.com/",
        "page_title": "Home",
        "referrer": "https://www.google.com/",
        "utm_source": "google",
        "utm_medium": "cpc",
        "utm_campaign": "winter",
        "utm_term": "trek",
        "utm_content": "hero",
        "utm_id": "1",
        "gclid": "gclid-value",
        "fbclid": "fbclid-value",
        "gbraid": "gbraid-value",
        "wbraid": "wbraid-value",
    }
    created = client.post("/api/v1/leads", json=lead)
    assert created.status_code == 201, created.text
    assert len(received) == 1
    posted = received[0]
    assert posted["path"] == "/hook"
    assert posted["secret"] == "local-secret"
    assert posted["idempotency"] == posted["body"]["idempotency_key"]
    assert set(posted["body"]) == set(PAYLOAD_KEYS)
    assert posted["body"]["event_type"] == "form_submission"
    assert posted["body"]["form_id"] == "hero_form"
    assert posted["body"]["contact_phone"] == "+919876543210"
    assert posted["body"]["utm_source"] == "google"
    assert posted["body"]["gclid"] == "gclid-value"
    assert posted["body"]["fbclid"] == "fbclid-value"
    assert posted["body"]["source_page_url"] == "https://globaleventstravels.com/"
    assert posted["body"]["submitted_at"].endswith("+05:30")

    deliveries = client.get("/api/v1/form-webhook/deliveries", headers=admin_headers)
    assert deliveries.status_code == 200
    text = deliveries.text
    assert "9876543210" not in text
    assert "local-secret" not in text
    assert deliveries.json()[0]["form_id"] == "hero_form"
    assert deliveries.json()[0]["last_status_code"] == 200

    _enable(client, admin_headers, "http://127.0.0.1:9/hook", secret="")
    again = client.post("/api/v1/leads", json={**lead, "name": "Second Person"})
    assert again.status_code == 201, again.text
    assert again.json()["name"] == "Second Person"
    failed = client.get("/api/v1/form-webhook/deliveries", headers=admin_headers).json()
    latest = next(
        row for row in failed if row["form_id"] == "hero_form" and row["status"] != "delivered"
    )
    assert latest["attempts"] >= 1
    assert latest["last_error"] in {"connection_error", "timeout"}
    assert "9876543210" not in json.dumps(failed)

    test = client.post("/api/v1/form-webhook/test", headers=admin_headers)
    # Port 9 is closed, so the test reports the failure instead of raising to the admin as 500.
    assert test.status_code == 200, test.text
    assert test.json()["ok"] is False
    assert test.json()["error"] in {"connection_error", "timeout"}
    assert test.json()["idempotency_key"].startswith("test:")
