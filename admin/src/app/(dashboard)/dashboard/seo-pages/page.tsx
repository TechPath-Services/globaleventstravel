"use client";

import { useEffect, useState, useCallback } from "react";
import Link from "next/link";
import {
  ArrowRightLeft,
  ExternalLink,
  FileUp,
  Pencil,
  Plus,
  Search,
  Trash2,
} from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Card, CardContent } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { useUIStore } from "@/store/ui.store";
import { PUBLIC_SITE_URL } from "@/services/marketing.service";
import { seoPagesService, type SeoPageListItem } from "@/services/seo-pages.service";

export default function SeoPagesListPage() {
  const { addToast } = useUIStore();
  const [items, setItems] = useState<SeoPageListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await seoPagesService.list({
        limit: 100,
        status: statusFilter || undefined,
        search: search.trim() || undefined,
      });
      setItems(res.items || []);
    } catch (e: any) {
      addToast({ type: "error", message: e.message || "Failed to load SEO pages" });
    } finally {
      setLoading(false);
    }
  }, [statusFilter, search, addToast]);

  useEffect(() => {
    const t = setTimeout(load, 250);
    return () => clearTimeout(t);
  }, [load]);

  const handleDelete = async (item: SeoPageListItem) => {
    if (!confirm(`Delete SEO page "${item.title}" (/${item.slug})?`)) return;
    try {
      await seoPagesService.remove(item.id);
      setItems((prev) => prev.filter((p) => p.id !== item.id));
      addToast({ type: "success", message: "SEO page deleted" });
    } catch (e: any) {
      addToast({ type: "error", message: e.message || "Delete failed" });
    }
  };

  return (
    <div>
      <PageHeader
        title="Dynamic SEO Pages"
        description="Root-level landing pages (globaleventstravels.com/{slug}) with live trek cards, comparison tables, and JSON-LD."
        breadcrumbs={[{ label: "Content" }, { label: "SEO Pages" }]}
        actions={
          <div className="flex flex-wrap gap-2">
            <Link href="/dashboard/seo-pages/import">
              <Button variant="outline">
                <FileUp className="h-4 w-4" /> Import .md
              </Button>
            </Link>
            <Link href="/dashboard/seo-pages/redirects">
              <Button variant="outline">
                <ArrowRightLeft className="h-4 w-4" /> Redirects
              </Button>
            </Link>
            <Link href="/dashboard/seo-pages/new">
              <Button>
                <Plus className="h-4 w-4" /> New SEO Page
              </Button>
            </Link>
          </div>
        }
      />

      <Card className="mb-6">
        <CardContent className="flex flex-wrap items-center gap-3 p-4">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-gray-400" />
            <Input
              className="pl-9"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by title or slug..."
            />
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border border-gray-300 px-3 py-2 text-sm"
          >
            <option value="">All statuses</option>
            <option value="draft">Draft</option>
            <option value="published">Published</option>
            <option value="archived">Archived</option>
          </select>
        </CardContent>
      </Card>

      <Card>
        <CardContent className="p-0">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200 text-left text-sm">
              <thead className="bg-gray-50 text-xs font-semibold uppercase tracking-wide text-gray-500">
                <tr>
                  <th className="px-4 py-3">Page</th>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">SEO Score</th>
                  <th className="px-4 py-3">Indexing</th>
                  <th className="px-4 py-3">Updated</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {loading ? (
                  <tr>
                    <td colSpan={7} className="px-4 py-8 text-center text-gray-500">
                      Loading SEO pages...
                    </td>
                  </tr>
                ) : items.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="px-4 py-10 text-center text-gray-500">
                      No SEO pages found. Click <strong>New SEO Page</strong> or{" "}
                      <strong>Import .md</strong> to create your first landing page.
                    </td>
                  </tr>
                ) : (
                  items.map((item) => (
                    <tr key={item.id} className="hover:bg-gray-50">
                      <td className="px-4 py-3">
                        <Link
                          href={`/dashboard/seo-pages/${item.id}`}
                          className="font-medium text-gray-900 hover:text-primary-600"
                        >
                          {item.title}
                        </Link>
                        <p className="text-xs font-mono text-gray-500">/{item.slug}</p>
                      </td>
                      <td className="px-4 py-3 capitalize text-gray-600">
                        {item.page_type.replace("_", " ")}
                      </td>
                      <td className="px-4 py-3">
                        <Badge
                          variant={
                            item.status === "published"
                              ? "success"
                              : item.status === "archived"
                              ? "warning"
                              : "default"
                          }
                        >
                          {item.status}
                        </Badge>
                      </td>
                      <td className="px-4 py-3">
                        {item.seo_score != null ? (
                          <Badge variant={item.seo_score >= 70 ? "success" : "warning"}>
                            {item.seo_score}/100
                          </Badge>
                        ) : (
                          <span className="text-gray-400">—</span>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        {item.noindex ? (
                          <Badge variant="warning">Noindex</Badge>
                        ) : (
                          <Badge variant="info">Indexed</Badge>
                        )}
                      </td>
                      <td className="px-4 py-3 text-xs text-gray-500">
                        {new Date(item.updated_at).toLocaleDateString()}
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex items-center justify-end gap-1">
                          {item.status === "published" && (
                            <a
                              href={`${PUBLIC_SITE_URL}/${item.slug}`}
                              target="_blank"
                              rel="noopener noreferrer"
                              title="View live page"
                              className="rounded p-1.5 text-gray-500 hover:bg-gray-100 hover:text-gray-900"
                            >
                              <ExternalLink className="h-4 w-4" />
                            </a>
                          )}
                          <Link
                            href={`/dashboard/seo-pages/${item.id}`}
                            title="Edit"
                            className="rounded p-1.5 text-gray-500 hover:bg-gray-100 hover:text-gray-900"
                          >
                            <Pencil className="h-4 w-4" />
                          </Link>
                          <button
                            type="button"
                            onClick={() => handleDelete(item)}
                            title="Delete"
                            className="rounded p-1.5 text-red-500 hover:bg-red-50"
                          >
                            <Trash2 className="h-4 w-4" />
                          </button>
                        </div>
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
