"use client";

import { useCallback, useEffect, useState } from "react";
import { Webhook } from "lucide-react";
import {
  formWebhookService,
  type FormWebhookDelivery,
  type FormWebhookTestResult,
} from "@/services/settings.service";
import { handleApiError } from "@/lib/api-client";

export function FormWebhookCard() {
  const [url, setUrl] = useState("");
  const [enabled, setEnabled] = useState(false);
  const [secret, setSecret] = useState("");
  const [secretConfigured, setSecretConfigured] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [messageOk, setMessageOk] = useState(true);
  const [testResult, setTestResult] = useState<FormWebhookTestResult | null>(null);
  const [deliveries, setDeliveries] = useState<FormWebhookDelivery[]>([]);

  const loadDeliveries = useCallback(async () => {
    const rows = await formWebhookService.deliveries();
    setDeliveries(rows);
  }, []);

  useEffect(() => {
    async function load() {
      try {
        const data = await formWebhookService.get();
        setUrl(data.url || "");
        setEnabled(data.enabled);
        setSecretConfigured(data.secret_configured);
        await loadDeliveries();
      } catch (error) {
        setMessage(handleApiError(error).message);
        setMessageOk(false);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [loadDeliveries]);

  const save = async (clearSecret = false) => {
    setSaving(true);
    setMessage(null);
    setTestResult(null);
    try {
      const payload: { url: string | null; enabled: boolean; secret?: string } = {
        url: url.trim() || null,
        enabled,
      };
      if (clearSecret) payload.secret = "";
      else if (secret.trim()) payload.secret = secret.trim();
      const updated = await formWebhookService.update(payload);
      setUrl(updated.url || "");
      setEnabled(updated.enabled);
      setSecretConfigured(updated.secret_configured);
      setSecret("");
      setMessage(clearSecret ? "Secret removed." : "Webhook settings saved.");
      setMessageOk(true);
    } catch (error) {
      setMessage(handleApiError(error).message);
      setMessageOk(false);
    } finally {
      setSaving(false);
    }
  };

  const sendTest = async () => {
    setTesting(true);
    setMessage(null);
    try {
      const result = await formWebhookService.sendTest();
      setTestResult(result);
      await loadDeliveries();
    } catch (error) {
      setTestResult(null);
      setMessage(handleApiError(error).message);
      setMessageOk(false);
    } finally {
      setTesting(false);
    }
  };

  return (
    <div className="rounded-lg border border-gray-200 bg-white p-6">
      <div className="mb-4 flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-sky-100">
          <Webhook className="h-5 w-5 text-sky-700" />
        </div>
        <div>
          <h2 className="font-semibold text-gray-900">Form webhook</h2>
          <p className="text-sm text-gray-500">
            After a lead, contact, or booking is saved, the API POSTs one JSON body to this URL.
            The visitor still sees the thank-you screen if the URL is down.
          </p>
        </div>
      </div>

      {loading ? (
        <p className="text-sm text-gray-500">Loading...</p>
      ) : (
        <div className="space-y-4">
          <div>
            <label htmlFor="form-webhook-url" className="mb-1 block text-sm font-medium text-gray-700">
              Webhook URL
            </label>
            <input
              id="form-webhook-url"
              type="url"
              value={url}
              onChange={(event) => setUrl(event.target.value)}
              placeholder="https://example.com/webhook"
              className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
            />
            <p className="mt-1 text-xs text-gray-500">
              https only. http is accepted for localhost so you can try a local receiver.
            </p>
          </div>

          <label className="flex items-center justify-between gap-4">
            <span className="text-sm text-gray-700">Forward form submissions</span>
            <input
              type="checkbox"
              checked={enabled}
              onChange={(event) => setEnabled(event.target.checked)}
              className="h-4 w-4 rounded border-gray-300 text-primary-600 focus:ring-primary-500"
              aria-label="Forward form submissions"
            />
          </label>

          <div>
            <label htmlFor="form-webhook-secret" className="mb-1 block text-sm font-medium text-gray-700">
              Secret header
            </label>
            <input
              id="form-webhook-secret"
              type="password"
              autoComplete="new-password"
              value={secret}
              onChange={(event) => setSecret(event.target.value)}
              placeholder={secretConfigured ? "••••••••  (leave blank to keep)" : "Optional X-Webhook-Secret value"}
              className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
            />
            {secretConfigured && (
              <p className="mt-1 text-xs text-gray-500">A secret is saved and is not shown again.</p>
            )}
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => save(false)}
              disabled={saving}
              className="rounded-lg bg-primary-600 px-4 py-2 text-sm font-medium text-white hover:bg-primary-700 disabled:opacity-50"
            >
              {saving ? "Saving..." : "Save webhook"}
            </button>
            <button
              type="button"
              onClick={sendTest}
              disabled={testing || !url.trim()}
              className="rounded-lg border border-gray-300 bg-white px-4 py-2 text-sm font-medium text-gray-800 hover:bg-gray-50 disabled:opacity-50"
            >
              {testing ? "Sending..." : "Send test"}
            </button>
            {secretConfigured && (
              <button
                type="button"
                onClick={() => save(true)}
                disabled={saving}
                className="rounded-lg px-4 py-2 text-sm font-medium text-red-700 hover:bg-red-50 disabled:opacity-50"
              >
                Remove secret
              </button>
            )}
          </div>

          {message && (
            <div className={`rounded-lg p-3 text-sm ${messageOk ? "bg-green-50 text-green-700" : "bg-red-50 text-red-700"}`}>
              {message}
            </div>
          )}

          {testResult && (
            <div
              className={`rounded-lg p-3 text-sm ${testResult.ok ? "bg-green-50 text-green-800" : "bg-amber-50 text-amber-900"}`}
              data-testid="webhook-test-result"
            >
              {testResult.ok
                ? `Test delivered. HTTP ${testResult.status_code}.`
                : `Test did not succeed. ${testResult.status_code ? `HTTP ${testResult.status_code}. ` : ""}${testResult.error || "No response."}`}
            </div>
          )}

          <div>
            <h3 className="mb-2 text-sm font-medium text-gray-900">Recent deliveries</h3>
            {deliveries.length === 0 ? (
              <p className="text-sm text-gray-500">No delivery attempts yet.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="min-w-full text-left text-sm">
                  <thead className="text-xs uppercase text-gray-500">
                    <tr>
                      <th className="py-2 pr-3">When</th>
                      <th className="py-2 pr-3">Form</th>
                      <th className="py-2 pr-3">Status</th>
                      <th className="py-2 pr-3">HTTP</th>
                      <th className="py-2 pr-3">Attempts</th>
                      <th className="py-2">Error</th>
                    </tr>
                  </thead>
                  <tbody>
                    {deliveries.map((row) => (
                      <tr key={row.id} className="border-t border-gray-100">
                        <td className="py-2 pr-3 whitespace-nowrap text-gray-600">
                          {row.created_at ? new Date(row.created_at).toLocaleString() : "—"}
                        </td>
                        <td className="py-2 pr-3 font-medium text-gray-900">{row.form_id}</td>
                        <td className="py-2 pr-3">{row.status}</td>
                        <td className="py-2 pr-3">{row.last_status_code ?? "—"}</td>
                        <td className="py-2 pr-3">{row.attempts}</td>
                        <td className="py-2 text-gray-600">{row.last_error || "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
