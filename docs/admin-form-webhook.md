# Form webhook (admin)

After a visitor submits a lead form, the contact form, or a booking, the API can POST one JSON body to a URL you save here. Saving the form does not wait on that URL. If the receiver is down, the visitor still sees the thank-you screen, and the API retries later.

## Where to set it

Admin → **Settings** → **Form webhook**.

- **Webhook URL.** Must be `https://`. `http://` is accepted only for `localhost` / `127.0.0.1` so you can point it at a local test receiver. Leave this blank until you are ready. Nothing is pre-filled.
- **Forward form submissions.** Off until you turn it on. Both a URL and this switch are required before live forms are forwarded.
- **Secret header.** Optional. When set, each POST includes `X-Webhook-Secret`. The value is masked after save and is not shown again. Leave the field blank to keep the current secret. Use **Remove secret** to clear it.
- **Send test.** Posts one sample body with `event_type` `test` and shows the HTTP status. You can send a test even when forwarding is off. It uses the saved URL.
- **Recent deliveries.** The last attempts: form id, status, HTTP code, attempt count, and a short error. Phone numbers and the secret are not listed.

## What gets sent

Schema version `1.0`. The body is flat except for a `fields` object. Full field list: `docs/forms-webhook-spec.md`.

Every POST also sends `Idempotency-Key`, the same value as `idempotency_key` (`lead:123`, `contact:45`, `booking:9`, or `test:…`). Retries reuse that key.

`submitted_at` is Indian Standard Time (`+05:30`). Phone numbers are E.164. A 10-digit Indian mobile is sent as `+91` plus those digits. The raw value is in `contact_phone_raw`.

Page URL, title, referrer, `utm_*`, `gclid`, `fbclid`, `gbraid`, and `wbraid` are captured in the browser (first-touch campaign data for the visit, current page at submit) and stored on the lead or contact row.

## Retries

The first attempt runs right after the form is saved, without blocking the response. Connect timeout is about 3 seconds and the read timeout is about 8 seconds.

Connection errors, timeouts, and HTTP 408, 429, and 5xx are retried at about 1 minute, then 5 minutes, then 30 minutes (four tries total). Other 4xx responses are not retried.

The API process has to stay running for those later tries. They are stored in `form_webhook_deliveries`, so a restart picks them up. Turning forwarding off stops new form posts from being queued. A test send still goes out.

## Deploy

No new environment variable is required. On startup the API adds the new columns and the delivery table:

- With `USE_ALEMBIC_MIGRATIONS=true`, Alembic revision `j8k9l0m1n2o3` runs.
- Otherwise `create_all()` creates the new table and `schema_patch` adds columns on existing databases.

Do not put the webhook URL in `.env`. Enter it in admin after deploy.

The chat widget script (`website_widget_script`) is unchanged.
