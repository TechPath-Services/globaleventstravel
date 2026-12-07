# Form webhook spec (schema 1.0)

Implemented in the API. An admin saves the URL under Settings → Form webhook (`docs/admin-form-webhook.md`). The browser never sees that URL.

Live forms that enqueue a delivery:

| Form | `form_id` | Handler |
| --- | --- | --- |
| Homepage hero (`LeadCaptureForm`) | `hero_form` | `POST /api/v1/leads` |
| Mobile sheet (`MobileStickyForm`) | `mobile_sticky` | `POST /api/v1/leads` |
| Trek page (`TrekLeadForm`) | `trek_page` | `POST /api/v1/leads` |
| Expedition page (`TrekLeadForm`) | `expedition_page` | `POST /api/v1/leads` |
| Student discount, quiz result, city page, budget quote (`MarketingLeadForm`) | `student_discount`, `quiz_winter`, `city_{slug}`, `budget_calculator` | `POST /api/v1/leads` |
| Contact page | `contact` | `POST /api/v1/contacts` |
| Booking API (no public form today) | `booking` | `POST /api/v1/bookings` |

Search forms, the blog newsletter box (it does not submit anywhere), WhatsApp links, and the Conwerz chat widget are not forwarded.

## Delivery

`app/services/form_webhook/payload.py` builds the body. `app/services/form_webhook/delivery.py` inserts `form_webhook_deliveries` after the form row is committed, then POSTs in a background task. A poller retries due rows about every 15 seconds while `FORM_WEBHOOK_WORKER` is true (the default).

- Header `Idempotency-Key` equals `idempotency_key`.
- Header `X-Webhook-Secret` is sent only when a secret is saved.
- Connect timeout 3s, read timeout 8s.
- Retry on connection errors, timeouts, 408, 429, and 5xx at about 1 / 5 / 30 minutes after the first attempt. Four attempts maximum.
- A failed delivery does not change the visitor's HTTP 201.

## Phone and time

`contact_phone` is E.164. 10-digit numbers starting 6–9, and the same number with a leading `0` or `91`, become `+91`. A value that already starts with `+` is kept when it has 8–15 digits. Anything else leaves `contact_phone` null and keeps `contact_phone_raw`.

`submitted_at` is `created_at` (stored as naive UTC) rendered in `Asia/Kolkata` as `YYYY-MM-DDTHH:MM:SS+05:30`.

## Attribution

The public site stores first-touch `utm_source`, `utm_medium`, `utm_campaign`, `utm_term`, `utm_content`, `utm_id`, `gclid`, `fbclid`, `gbraid`, `wbraid`, `ref`, and the external referrer in `sessionStorage` (`get.formAttribution.v1`). The page URL and title are the page at submit time. Nullable columns on `leads`, `contact_messages`, and `bookings` hold them. They are no longer always null. A visit that never had a parameter still sends null.

`expedition_page` sets `interest_type` to `expedition` even though older rows defaulted that column to `trek`.

`interest_price_inr` is the package starting price in rupees, read from the trek or expedition when the slug resolves. A selected calculator batch uses that batch's price. Lookup failures send null. The calculator's all-in estimate stays in `fields.quote_group_total_inr`.

Marketing `notes` are copied to `message` and parsed into `fields` (college, quiz answers, city, breakdown query).

## Body

Every POST includes every key. Use null when the form does not have that fact. `fields` values are scalars.

| Key | Required non-null |
| --- | --- |
| `schema_version` | `"1.0"` |
| `event_type` | `form_submission`, or `test` for the admin button |
| `form_id`, `form_name`, `submitted_at`, `source_site` | yes |
| `contact_name`, `lead_id`, `idempotency_key`, `record_table` | yes |
| `contact_phone` | yes for current lead forms |
| `contact_email` | yes for trek, expedition, and contact |
| attribution, interest, `message`, `consent_*` | null when unknown |
| `fields` | object, possibly empty |

```json
{
  "schema_version": "1.0",
  "event_type": "form_submission",
  "form_id": "trek_page",
  "form_name": "Trek page itinerary",
  "submitted_at": "2026-12-07T20:45:00+05:30",
  "source_site": "globaleventstravels.com",
  "source_page_url": "https://globaleventstravels.com/treks/kedarkantha",
  "source_page_title": "Kedarkantha Trek",
  "source_referrer": "https://www.google.com/",
  "utm_source": "google",
  "utm_medium": "cpc",
  "utm_campaign": "winter",
  "utm_term": "kedarkantha",
  "utm_content": "ad",
  "utm_id": "cmp-1",
  "gclid": "g-1",
  "fbclid": null,
  "gbraid": null,
  "wbraid": null,
  "ref": null,
  "contact_name": "Asha Rao",
  "contact_phone": "+919876543210",
  "contact_phone_raw": "9876543210",
  "contact_email": "asha@example.com",
  "interest_type": "trek",
  "interest_slug": "kedarkantha",
  "interest_name": "Kedarkantha Trek",
  "interest_batch_id": null,
  "interest_batch_date": null,
  "interest_group_size": null,
  "interest_budget": null,
  "interest_price_inr": 12999,
  "message": null,
  "consent_privacy_notice": "100% Safe & Secure",
  "consent_newsletter": null,
  "lead_id": "lead:4823",
  "idempotency_key": "lead:4823",
  "record_table": "leads",
  "record_status": "new",
  "fields": { "price_display": "₹12,999" }
}
```

`record_table` is `leads`, `contact_messages`, or `bookings`. `record_status` is the row status (`new`, `unread`, or `pending` on create).

### `fields` by form

| `form_id` | `fields` |
| --- | --- |
| `hero_form`, `mobile_sticky` | `variant` = `minimal`, `preselected_trek_slug` null |
| `trek_page`, `expedition_page` | `price_display` when a price was found |
| `student_discount` | `college`, and `ref` when present |
| `quiz_winter` | `quiz_persona`, `quiz_experience`, `quiz_fitness`, `quiz_days`, `quiz_moment`, `quiz_cold`, `quiz_from`, `quiz_company`, `quiz_budget`. `interest_budget` is `low`, `mid`, or `any` |
| `city_{slug}` | `departure_city`, `departure_city_slug` |
| `budget_calculator` | `quote_summary`, `quote_group_total_inr`, `students`, `from_city`, `route_id`, `custom_travel_inr`, `nights_before`, `nights_after`, `hotel`, `gear`, `offloading`, `insurance`, `buffer_percent`. `interest_group_size` and `interest_batch_id` come from the breakdown URL |
| `contact` | `subject`, `subject_label`. `consent_newsletter` is the checkbox |
| `booking` | `preferred_date`, `trek_id`. `interest_group_size` is `group_size`. An ISO date is also `interest_batch_date` |

Consent copy on lead forms is the fixed notice shown in the component. There is still no consent checkbox except the contact newsletter opt-in.
