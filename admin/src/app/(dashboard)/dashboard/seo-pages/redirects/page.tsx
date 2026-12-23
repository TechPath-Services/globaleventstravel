"use client";

import { useEffect, useState, useCallback } from "react";
import { Plus, Trash2 } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Card, CardContent, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { Input } from "@/components/ui/Input";
import { useUIStore } from "@/store/ui.store";
import { seoRedirectsService, type SeoRedirect } from "@/services/seo-pages.service";

export default function SeoRedirectsPage() {
  const { addToast } = useUIStore();
  const [rows, setRows] = useState<SeoRedirect[]>([]);
  const [loading, setLoading] = useState(true);
  const [sourcePath, setSourcePath] = useState("");
  const [targetUrl, setTargetUrl] = useState("");
  const [statusCode, setStatusCode] = useState(301);
  const [notes, setNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      setRows(await seoRedirectsService.list());
    } catch (e: any) {
      addToast({ type: "error", message: e.message || "Failed to load redirects" });
    } finally {
      setLoading(false);
    }
  }, [addToast]);

  useEffect(() => {
    load();
  }, [load]);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!sourcePath.trim() || !targetUrl.trim()) return;
    setSubmitting(true);
    try {
      const created = await seoRedirectsService.create({
        source_path: sourcePath.trim(),
        target_url: targetUrl.trim(),
        status_code: statusCode,
        is_active: true,
        notes: notes.trim() || undefined,
      });
      setRows((prev) => [created, ...prev]);
      setSourcePath("");
      setTargetUrl("");
      setNotes("");
      addToast({ type: "success", message: "Redirect created (live within 60s)" });
    } catch (err: any) {
      addToast({ type: "error", message: err.message || "Failed to create redirect" });
    } finally {
      setSubmitting(false);
    }
  };

  const toggleActive = async (row: SeoRedirect) => {
    try {
      const updated = await seoRedirectsService.update(row.id, { is_active: !row.is_active });
      setRows((prev) => prev.map((r) => (r.id === row.id ? updated : r)));
    } catch (err: any) {
      addToast({ type: "error", message: err.message || "Failed to toggle redirect" });
    }
  };

  const handleDelete = async (row: SeoRedirect) => {
    if (!confirm(`Delete redirect ${row.source_path} → ${row.target_url}?`)) return;
    try {
      await seoRedirectsService.remove(row.id);
      setRows((prev) => prev.filter((r) => r.id !== row.id));
      addToast({ type: "success", message: "Redirect deleted" });
    } catch (err: any) {
      addToast({ type: "error", message: err.message || "Failed to delete redirect" });
    }
  };

  return (
    <div>
      <PageHeader
        title="URL Redirects"
        description="Manage 301/302 redirects applied automatically by the storefront middleware (60s cache)."
        breadcrumbs={[
          { label: "Content" },
          { label: "SEO Pages", href: "/dashboard/seo-pages" },
          { label: "Redirects" },
        ]}
      />

      <Card className="mb-6">
        <CardHeader>
          <h3 className="text-base font-semibold text-gray-900">Add Redirect</h3>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleAdd} className="grid gap-3 sm:grid-cols-12">
            <div className="sm:col-span-3">
              <Input
                value={sourcePath}
                onChange={(e) => setSourcePath(e.target.value)}
                placeholder="/old-slug"
                required
              />
            </div>
            <div className="sm:col-span-4">
              <Input
                value={targetUrl}
                onChange={(e) => setTargetUrl(e.target.value)}
                placeholder="/new-slug or https://..."
                required
              />
            </div>
            <div className="sm:col-span-2">
              <select
                value={statusCode}
                onChange={(e) => setStatusCode(Number(e.target.value))}
                className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
              >
                <option value={301}>301 Permanent</option>
                <option value={302}>302 Temporary</option>
              </select>
            </div>
            <div className="sm:col-span-2">
              <Input
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Notes (optional)"
              />
            </div>
            <div className="sm:col-span-1">
              <Button type="submit" disabled={submitting} className="w-full">
                <Plus className="h-4 w-4" />
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardContent className="p-0">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200 text-left text-sm">
              <thead className="bg-gray-50 text-xs font-semibold uppercase tracking-wide text-gray-500">
                <tr>
                  <th className="px-4 py-3">Source Path</th>
                  <th className="px-4 py-3">Target URL</th>
                  <th className="px-4 py-3">Code</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Notes</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {loading ? (
                  <tr>
                    <td colSpan={6} className="px-4 py-8 text-center text-gray-500">
                      Loading redirects...
                    </td>
                  </tr>
                ) : rows.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="px-4 py-8 text-center text-gray-500">
                      No custom redirects configured yet.
                    </td>
                  </tr>
                ) : (
                  rows.map((row) => (
                    <tr key={row.id} className="hover:bg-gray-50">
                      <td className="px-4 py-3 font-mono text-xs text-gray-900">{row.source_path}</td>
                      <td className="px-4 py-3 font-mono text-xs text-primary-700">{row.target_url}</td>
                      <td className="px-4 py-3">{row.status_code}</td>
                      <td className="px-4 py-3">
                        <button type="button" onClick={() => toggleActive(row)}>
                          <Badge variant={row.is_active ? "success" : "default"}>
                            {row.is_active ? "Active" : "Paused"}
                          </Badge>
                        </button>
                      </td>
                      <td className="px-4 py-3 text-xs text-gray-500">{row.notes || "—"}</td>
                      <td className="px-4 py-3 text-right">
                        <button
                          type="button"
                          onClick={() => handleDelete(row)}
                          className="rounded p-1.5 text-red-500 hover:bg-red-50"
                          title="Delete redirect"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
