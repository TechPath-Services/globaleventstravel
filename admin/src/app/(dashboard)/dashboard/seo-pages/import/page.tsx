"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { AlertTriangle, CheckCircle2, FileUp, Loader2 } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Card, CardContent, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { Textarea } from "@/components/ui/Textarea";
import { useUIStore } from "@/store/ui.store";
import {
  seoPagesService,
  type MarkdownImportPreviewResponse,
} from "@/services/seo-pages.service";

const SAMPLE_MD = `---
title: "Winter Treks in Uttarakhand"
slug: winter-treks-in-uttarakhand
page_type: region
focus_keyword: "winter treks in uttarakhand"
meta_title: "Winter Treks in Uttarakhand | Global Events"
meta_description: "Explore the best winter snow treks in Uttarakhand with verified forest permits, trained leaders, and live upcoming batch dates."
answer_summary: "Global Events Travels runs guided winter snow treks across Uttarakhand including Kedarkantha, Kuari Pass, Brahmatal, and Dayara Bugyal from December to March with verified Forest Department permits."
trek_filter:
  seasons: ["December", "January", "February", "March"]
  location_contains: ["Uttarakhand", "Rishikesh", "Dehradun", "Chamoli", "Uttarkashi"]
  sort: "display_order"
faqs:
  - question: "Which is the best beginner winter trek in Uttarakhand?"
    answer: "Kedarkantha and Dayara Bugyal are ideal for first-time winter trekkers."
---
# Winter Treks in Uttarakhand

Write your guide content here using **Markdown**.
`;

export default function ImportSeoPageMarkdown() {
  const router = useRouter();
  const { addToast } = useUIStore();
  const [markdown, setMarkdown] = useState("");
  const [overwrite, setOverwrite] = useState(false);
  const [preview, setPreview] = useState<MarkdownImportPreviewResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [importing, setImporting] = useState(false);

  const handleFileChange = async (file?: File | null) => {
    if (!file) return;
    const text = await file.text();
    setMarkdown(text);
    setPreview(null);
  };

  const handlePreview = async () => {
    if (!markdown.trim()) {
      addToast({ type: "error", message: "Paste or upload a Markdown file first." });
      return;
    }
    setLoading(true);
    try {
      const res = await seoPagesService.previewMarkdownImport(markdown);
      setPreview(res);
    } catch (e: any) {
      addToast({ type: "error", message: e.message || "Preview failed" });
    } finally {
      setLoading(false);
    }
  };

  const handleImport = async () => {
    setImporting(true);
    try {
      const created = await seoPagesService.importMarkdown(markdown, overwrite);
      addToast({ type: "success", message: "Imported as Draft!" });
      router.push(`/dashboard/seo-pages/${created.id}`);
    } catch (e: any) {
      addToast({ type: "error", message: e.message || "Import failed" });
    } finally {
      setImporting(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="Import SEO Page from Markdown (.md)"
        description="Upload or paste a Markdown document with YAML frontmatter. All imports start as Draft."
        breadcrumbs={[
          { label: "Content" },
          { label: "SEO Pages", href: "/dashboard/seo-pages" },
          { label: "Import .md" },
        ]}
        actions={
          <Button variant="outline" onClick={() => setMarkdown(SAMPLE_MD)}>
            Load Sample Template
          </Button>
        }
      />

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-7">
          <CardHeader>
            <h3 className="text-base font-semibold text-gray-900">Markdown Input</h3>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <label className="mb-1 block text-sm font-medium text-gray-700">
                Upload .md file
              </label>
              <input
                type="file"
                accept=".md,.markdown,text/markdown,text/plain"
                onChange={(e) => handleFileChange(e.target.files?.[0])}
                className="block w-full text-sm text-gray-600"
              />
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium text-gray-700">
                Or paste Markdown with YAML frontmatter
              </label>
              <Textarea
                rows={18}
                className="font-mono text-xs"
                value={markdown}
                onChange={(e) => setMarkdown(e.target.value)}
                placeholder="---
title: ...
slug: ...
---
# Heading"
              />
            </div>

            <label className="flex items-center gap-2 text-sm text-gray-700">
              <input
                type="checkbox"
                checked={overwrite}
                onChange={(e) => setOverwrite(e.target.checked)}
              />
              <span>Overwrite existing SEO page if slug already exists (still saved as Draft)</span>
            </label>

            <div className="flex gap-2">
              <Button type="button" variant="outline" onClick={handlePreview} disabled={loading}>
                {loading && <Loader2 className="h-4 w-4 animate-spin" />}
                Preview Parsed Fields
              </Button>
              <Button
                type="button"
                onClick={handleImport}
                disabled={importing || !markdown.trim() || (preview?.errors.length ?? 0) > 0}
              >
                {importing ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileUp className="h-4 w-4" />}
                Import as Draft
              </Button>
            </div>
          </CardContent>
        </Card>

        <Card className="lg:col-span-5">
          <CardHeader>
            <h3 className="text-base font-semibold text-gray-900">Parsed Preview</h3>
          </CardHeader>
          <CardContent className="space-y-4 text-sm">
            {!preview ? (
              <p className="text-gray-500">
                Click <strong>Preview Parsed Fields</strong> to validate frontmatter, slug
                availability, and SEO score before importing.
              </p>
            ) : (
              <>
                {preview.errors.length > 0 && (
                  <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-red-800">
                    <p className="font-semibold">Errors (fix before importing):</p>
                    <ul className="mt-1 list-disc pl-4 text-xs">
                      {preview.errors.map((e, i) => (
                        <li key={i}>{e}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {preview.warnings.length > 0 && (
                  <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-amber-900">
                    <p className="font-semibold">Warnings:</p>
                    <ul className="mt-1 list-disc pl-4 text-xs">
                      {preview.warnings.map((w, i) => (
                        <li key={i}>{w}</li>
                      ))}
                    </ul>
                  </div>
                )}

                <div className="space-y-1.5 rounded-lg border border-gray-200 p-3 text-xs">
                  <p>
                    <strong>Title:</strong> {String(preview.fields.title || "—")}
                  </p>
                  <p>
                    <strong>Slug:</strong> /{String(preview.fields.slug || "—")}{" "}
                    {preview.slug_available ? (
                      <span className="inline-flex items-center gap-1 text-green-600">
                        <CheckCircle2 className="h-3.5 w-3.5" /> Available
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 text-amber-700">
                        <AlertTriangle className="h-3.5 w-3.5" /> {preview.slug_conflict_reason}
                      </span>
                    )}
                  </p>
                  <p>
                    <strong>Page Type:</strong> {String(preview.fields.page_type || "collection")}
                  </p>
                  <p>
                    <strong>SEO Score:</strong>{" "}
                    <Badge variant={preview.seo.score >= 70 ? "success" : "warning"}>
                      {preview.seo.score}/100
                    </Badge>
                  </p>
                </div>
              </>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
