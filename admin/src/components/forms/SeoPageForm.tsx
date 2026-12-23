"use client";

import { useEffect, useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import {
  AlertTriangle,
  CheckCircle2,
  ExternalLink,
  Eye,
  History,
  Loader2,
  Plus,
  RefreshCw,
  Save,
  Trash2,
  X,
} from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { Card, CardContent, CardHeader } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { Textarea } from "@/components/ui/Textarea";
import { ImageUpload } from "@/components/ui/ImageUpload";
import { RichTextEditor } from "@/components/editors/RichTextEditor";
import { useUIStore } from "@/store/ui.store";
import { PUBLIC_SITE_URL } from "@/services/marketing.service";
import { trekService } from "@/services/trek.service";
import {
  seoPagesService,
  type ResolvedTrek,
  type SeoFaqItem,
  type SeoHowToItem,
  type SeoPage,
  type SeoPagePayload,
  type SeoPageRevision,
  type SeoRelatedLinkItem,
  type SeoReportResponse,
  type TrekFilter,
} from "@/services/seo-pages.service";
import type { TrekListItem } from "@/types/api";

const PAGE_TYPES = [
  { value: "collection", label: "Collection" },
  { value: "season_month", label: "Season / Month" },
  { value: "region", label: "Region / State" },
  { value: "budget", label: "Budget" },
  { value: "difficulty", label: "Difficulty" },
  { value: "city_hub", label: "City Hub" },
  { value: "custom", label: "Custom (No min treks)" },
];

const SCHEMA_TYPES = ["CollectionPage", "WebPage", "Article"];
const MONTHS = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
];
const DIFFICULTIES = ["easy", "moderate", "difficult", "challenging", "extreme"];

function slugify(input: string): string {
  return input
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9-]+/g, "-")
    .replace(/-{2,}/g, "-")
    .replace(/^-|-$/g, "");
}

function toDatetimeLocal(iso?: string | null): string {
  if (!iso) return "";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

function wordCount(text: string): number {
  return text.trim() ? text.trim().split(/\s+/).length : 0;
}

interface Props {
  initialData?: SeoPage;
}

type TabKey = "content" | "treks" | "faqs" | "seo" | "revisions";

export function SeoPageForm({ initialData }: Props) {
  const router = useRouter();
  const { addToast } = useUIStore();
  const isEdit = Boolean(initialData?.id);

  const [activeTab, setActiveTab] = useState<TabKey>("content");
  const [saving, setSaving] = useState(false);

  // Core content state
  const [title, setTitle] = useState(initialData?.title || "");
  const [slug, setSlug] = useState(initialData?.slug || "");
  const [slugTouched, setSlugTouched] = useState(isEdit);
  const [slugStatus, setSlugStatus] = useState<{ checking: boolean; available?: boolean; reason?: string | null }>({
    checking: false,
  });
  const [pageType, setPageType] = useState(initialData?.page_type || "collection");
  const [h1, setH1] = useState(initialData?.h1 || "");
  const [subtitle, setSubtitle] = useState(initialData?.subtitle || "");
  const [heroImage, setHeroImage] = useState(initialData?.hero_image || "");
  const [heroImageAlt, setHeroImageAlt] = useState(initialData?.hero_image_alt || "");
  const [answerSummary, setAnswerSummary] = useState(initialData?.answer_summary || "");
  const [introHtml, setIntroHtml] = useState(initialData?.intro_html || "");
  const [bodyHtml, setBodyHtml] = useState(initialData?.body_html || "");
  const [howto, setHowto] = useState<SeoHowToItem[]>(initialData?.howto || []);
  const [relatedLinks, setRelatedLinks] = useState<SeoRelatedLinkItem[]>(initialData?.related_links || []);

  // Treks filter state
  const [seasons, setSeasons] = useState<string[]>(initialData?.trek_filter?.seasons || []);
  const [difficulties, setDifficulties] = useState<string[]>(initialData?.trek_filter?.difficulties || []);
  const [minPrice, setMinPrice] = useState<string>(
    initialData?.trek_filter?.min_price != null ? String(initialData.trek_filter.min_price) : ""
  );
  const [maxPrice, setMaxPrice] = useState<string>(
    initialData?.trek_filter?.max_price != null ? String(initialData.trek_filter.max_price) : ""
  );
  const [minDuration, setMinDuration] = useState<string>(
    initialData?.trek_filter?.min_duration != null ? String(initialData.trek_filter.min_duration) : ""
  );
  const [maxDuration, setMaxDuration] = useState<string>(
    initialData?.trek_filter?.max_duration != null ? String(initialData.trek_filter.max_duration) : ""
  );
  const [locationText, setLocationText] = useState<string>(
    (initialData?.trek_filter?.location_contains || []).join(", ")
  );
  const [pickupCity, setPickupCity] = useState<string>(initialData?.trek_filter?.pickup_city || "");
  const [sortOrder, setSortOrder] = useState<TrekFilter["sort"]>(
    initialData?.trek_filter?.sort || "display_order"
  );
  const [minTreks, setMinTreks] = useState<number>(initialData?.min_treks ?? 3);
  const [pinnedIds, setPinnedIds] = useState<number[]>(initialData?.pinned_trek_ids || []);
  const [excludedIds, setExcludedIds] = useState<number[]>(initialData?.excluded_trek_ids || []);

  // FAQs
  const [faqs, setFaqs] = useState<SeoFaqItem[]>(initialData?.faqs || []);

  // SEO
  const [focusKeyword, setFocusKeyword] = useState(initialData?.focus_keyword || "");
  const [metaTitle, setMetaTitle] = useState(initialData?.meta_title || "");
  const [metaDescription, setMetaDescription] = useState(initialData?.meta_description || "");
  const [canonicalUrl, setCanonicalUrl] = useState(initialData?.canonical_url || "");
  const [ogImage, setOgImage] = useState(initialData?.og_image || "");
  const [noindex, setNoindex] = useState<boolean>(Boolean(initialData?.noindex));
  const [schemaType, setSchemaType] = useState(initialData?.schema_type || "CollectionPage");
  const [status, setStatus] = useState<"draft" | "published" | "archived">(
    initialData?.status || "draft"
  );
  const [publishedAt, setPublishedAt] = useState(toDatetimeLocal(initialData?.published_at));
  const [lastReviewedAt, setLastReviewedAt] = useState(toDatetimeLocal(initialData?.last_reviewed_at));
  const [notes, setNotes] = useState(initialData?.notes || "");

  // Auxiliary data
  const [allTreks, setAllTreks] = useState<TrekListItem[]>([]);
  const [matchedTreks, setMatchedTreks] = useState<ResolvedTrek[]>([]);
  const [resolvingTreks, setResolvingTreks] = useState(false);
  const [seoReport, setSeoReport] = useState<SeoReportResponse | null>(null);
  const [revisions, setRevisions] = useState<SeoPageRevision[]>([]);
  const [previewToken, setPreviewToken] = useState<string | null>(null);
  const [previewOpen, setPreviewOpen] = useState(false);
  const [previewLoading, setPreviewLoading] = useState(false);

  const buildTrekFilter = useCallback((): TrekFilter => {
    const locTerms = locationText
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    return {
      seasons: seasons.length ? seasons : undefined,
      difficulties: difficulties.length ? difficulties : undefined,
      min_price: minPrice ? Number(minPrice) : null,
      max_price: maxPrice ? Number(maxPrice) : null,
      min_duration: minDuration ? Number(minDuration) : null,
      max_duration: maxDuration ? Number(maxDuration) : null,
      location_contains: locTerms.length ? locTerms : undefined,
      pickup_city: pickupCity.trim() || null,
      sort: sortOrder || "display_order",
    };
  }, [seasons, difficulties, minPrice, maxPrice, minDuration, maxDuration, locationText, pickupCity, sortOrder]);

  const buildPayload = useCallback((): SeoPagePayload => ({
    title: title.trim(),
    slug: slug.trim().toLowerCase(),
    page_type: pageType,
    h1: h1.trim() || null,
    subtitle: subtitle.trim() || null,
    hero_image: heroImage.trim() || null,
    hero_image_alt: heroImageAlt.trim() || null,
    answer_summary: answerSummary.trim() || null,
    intro_html: introHtml.trim() || null,
    body_html: bodyHtml.trim() || null,
    howto: howto.filter((h) => h.step.trim() && h.text.trim()),
    trek_filter: buildTrekFilter(),
    pinned_trek_ids: pinnedIds,
    excluded_trek_ids: excludedIds,
    min_treks: Number(minTreks) || 0,
    faqs: faqs.filter((f) => f.question.trim() && f.answer.trim()),
    related_links: relatedLinks.filter((r) => r.title.trim() && r.url.trim()),
    meta_title: metaTitle.trim() || null,
    meta_description: metaDescription.trim() || null,
    focus_keyword: focusKeyword.trim() || null,
    canonical_url: canonicalUrl.trim() || null,
    og_image: ogImage.trim() || null,
    noindex,
    schema_type: schemaType,
    status,
    published_at: publishedAt ? new Date(publishedAt).toISOString() : null,
    last_reviewed_at: lastReviewedAt ? new Date(lastReviewedAt).toISOString() : null,
    notes: notes.trim() || null,
  }), [
    title, slug, pageType, h1, subtitle, heroImage, heroImageAlt, answerSummary,
    introHtml, bodyHtml, howto, buildTrekFilter, pinnedIds, excludedIds, minTreks,
    faqs, relatedLinks, metaTitle, metaDescription, focusKeyword, canonicalUrl,
    ogImage, noindex, schemaType, status, publishedAt, lastReviewedAt, notes,
  ]);

  // Load published treks for pin/exclude pickers
  useEffect(() => {
    trekService
      .list({ status: "published", limit: 100 })
      .then((res) => setAllTreks(res.items || []))
      .catch(() => {});
  }, []);

  // Load SEO report & revisions on edit
  useEffect(() => {
    if (!initialData?.id) return;
    seoPagesService.getSeoReport(initialData.id).then(setSeoReport).catch(() => {});
    seoPagesService.listRevisions(initialData.id).then(setRevisions).catch(() => {});
  }, [initialData?.id]);

  // Live slug check
  useEffect(() => {
    const clean = slug.trim().toLowerCase();
    if (!clean) {
      setSlugStatus({ checking: false });
      return;
    }
    const timer = setTimeout(() => {
      setSlugStatus({ checking: true });
      seoPagesService
        .checkSlug(clean, initialData?.id)
        .then((res) =>
          setSlugStatus({ checking: false, available: res.available, reason: res.reason })
        )
        .catch(() => setSlugStatus({ checking: false }));
    }, 350);
    return () => clearTimeout(timer);
  }, [slug, initialData?.id]);

  // Live trek filter resolution
  useEffect(() => {
    const timer = setTimeout(() => {
      setResolvingTreks(true);
      seoPagesService
        .resolveTreks({
          trek_filter: buildTrekFilter(),
          pinned_trek_ids: pinnedIds,
          excluded_trek_ids: excludedIds,
        })
        .then(setMatchedTreks)
        .catch(() => setMatchedTreks([]))
        .finally(() => setResolvingTreks(false));
    }, 350);
    return () => clearTimeout(timer);
  }, [buildTrekFilter, pinnedIds, excludedIds]);

  const handleTitleChange = (val: string) => {
    setTitle(val);
    if (!slugTouched) {
      setSlug(slugify(val));
    }
  };

  const toggleItem = (list: string[], setList: (v: string[]) => void, item: string) => {
    setList(list.includes(item) ? list.filter((x) => x !== item) : [...list, item]);
  };

  const handleSave = async () => {
    if (!title.trim() || !slug.trim()) {
      addToast({ type: "error", message: "Title and Slug are required." });
      return;
    }
    setSaving(true);
    try {
      const payload = buildPayload();
      if (isEdit && initialData?.id) {
        const updated = await seoPagesService.update(initialData.id, payload);
        addToast({ type: "success", message: "SEO page saved" });
        seoPagesService.getSeoReport(updated.id).then(setSeoReport).catch(() => {});
        seoPagesService.listRevisions(updated.id).then(setRevisions).catch(() => {});
      } else {
        const created = await seoPagesService.create(payload);
        addToast({ type: "success", message: "SEO page created" });
        router.push(`/dashboard/seo-pages/${created.id}`);
      }
    } catch (e: any) {
      addToast({ type: "error", message: e.message || "Failed to save SEO page" });
    } finally {
      setSaving(false);
    }
  };

  const handleLivePreview = async () => {
    setPreviewLoading(true);
    try {
      const res = await seoPagesService.createPreview({
        ...buildPayload(),
        token: previewToken,
      });
      setPreviewToken(res.token);
      setSeoReport(res.seo);
      setPreviewOpen(true);
    } catch (e: any) {
      addToast({ type: "error", message: e.message || "Preview failed" });
    } finally {
      setPreviewLoading(false);
    }
  };

  const handleRestoreRevision = async (revId: number) => {
    if (!initialData?.id) return;
    if (!confirm("Restore this revision? Current state will be saved as a revision too.")) return;
    try {
      await seoPagesService.restoreRevision(initialData.id, revId);
      addToast({ type: "success", message: "Revision restored — reloading..." });
      window.location.reload();
    } catch (e: any) {
      addToast({ type: "error", message: e.message || "Failed to restore revision" });
    }
  };

  const score = seoReport?.score ?? initialData?.seo_score ?? null;
  const summaryWords = wordCount(answerSummary);
  const effectiveMetaTitle = metaTitle.trim() || title.trim() || "Page Title";
  const effectiveMetaDesc =
    metaDescription.trim() || answerSummary.trim() || subtitle.trim() || "Meta description preview...";
  const effectiveCanonical =
    canonicalUrl.trim() || `${PUBLIC_SITE_URL}/${slug || "your-slug"}`;
  const previewUrl = previewToken ? `${PUBLIC_SITE_URL}/preview/${previewToken}` : "";

  const tabs: { key: TabKey; label: string }[] = [
    { key: "content", label: "Content" },
    { key: "treks", label: `Treks (${matchedTreks.length})` },
    { key: "faqs", label: `FAQs (${faqs.length})` },
    { key: "seo", label: "SEO & Meta" },
    ...(isEdit ? [{ key: "revisions" as TabKey, label: `Revisions (${revisions.length})` }] : []),
  ];

  return (
    <div className="grid gap-6 lg:grid-cols-12">
      {/* Main editor column */}
      <div className="space-y-6 lg:col-span-8">
        {/* Tabs bar */}
        <div className="flex flex-wrap gap-2 border-b border-gray-200 pb-3">
          {tabs.map((t) => (
            <button
              key={t.key}
              type="button"
              onClick={() => setActiveTab(t.key)}
              className={`rounded-lg px-4 py-2 text-sm font-medium transition ${
                activeTab === t.key
                  ? "bg-primary-600 text-white"
                  : "bg-gray-100 text-gray-700 hover:bg-gray-200"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        {/* CONTENT TAB */}
        {activeTab === "content" && (
          <div className="space-y-6">
            <Card>
              <CardHeader>
                <h3 className="text-base font-semibold text-gray-900">Page Identity &amp; Hero</h3>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label className="mb-1 block text-sm font-medium text-gray-700">Title *</label>
                    <Input
                      value={title}
                      onChange={(e) => handleTitleChange(e.target.value)}
                      placeholder="Winter Treks in Uttarakhand"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-sm font-medium text-gray-700">Page Type</label>
                    <select
                      value={pageType}
                      onChange={(e) => setPageType(e.target.value)}
                      className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                    >
                      {PAGE_TYPES.map((pt) => (
                        <option key={pt.value} value={pt.value}>
                          {pt.label}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <div>
                  <label className="mb-1 block text-sm font-medium text-gray-700">
                    URL Slug * (served at {PUBLIC_SITE_URL}/{slug || "slug"})
                  </label>
                  <Input
                    value={slug}
                    onChange={(e) => {
                      setSlugTouched(true);
                      setSlug(slugify(e.target.value));
                    }}
                    placeholder="winter-treks-in-uttarakhand"
                  />
                  {slugStatus.checking && (
                    <p className="mt-1 text-xs text-gray-500">Checking slug availability...</p>
                  )}
                  {!slugStatus.checking && slugStatus.available === true && (
                    <p className="mt-1 text-xs text-green-600">✓ Slug is available</p>
                  )}
                  {!slugStatus.checking && slugStatus.available === false && (
                    <p className="mt-1 text-xs text-red-600">✗ {slugStatus.reason}</p>
                  )}
                </div>

                <div>
                  <label className="mb-1 block text-sm font-medium text-gray-700">H1 Heading</label>
                  <Input
                    value={h1}
                    onChange={(e) => setH1(e.target.value)}
                    placeholder="Leave blank to use Title as H1"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-sm font-medium text-gray-700">Subtitle</label>
                  <Textarea
                    rows={2}
                    value={subtitle}
                    onChange={(e) => setSubtitle(e.target.value)}
                    placeholder="Short, reassuring hero subheadline..."
                  />
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label className="mb-1 block text-sm font-medium text-gray-700">Hero Image</label>
                    <ImageUpload value={heroImage} onChange={setHeroImage} folder="seo-pages" />
                  </div>
                  <div>
                    <label className="mb-1 block text-sm font-medium text-gray-700">
                      Hero Image Alt Text
                    </label>
                    <Input
                      value={heroImageAlt}
                      onChange={(e) => setHeroImageAlt(e.target.value)}
                      placeholder="Snow-covered Himalayan trail in Uttarakhand"
                    />
                  </div>
                </div>

                <div>
                  <div className="mb-1 flex items-center justify-between">
                    <label className="text-sm font-medium text-gray-700">
                      Answer Summary (&ldquo;In short&rdquo; GEO box)
                    </label>
                    <span
                      className={`text-xs font-medium ${
                        summaryWords >= 40 && summaryWords <= 60 ? "text-green-600" : "text-amber-600"
                      }`}
                    >
                      {summaryWords} words (target 40–60)
                    </span>
                  </div>
                  <Textarea
                    rows={3}
                    value={answerSummary}
                    onChange={(e) => setAnswerSummary(e.target.value)}
                    placeholder="40-60 word direct answer for AI search engines and trekkers..."
                  />
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <h3 className="text-base font-semibold text-gray-900">Intro &amp; Main Body Content</h3>
              </CardHeader>
              <CardContent className="space-y-6">
                <div>
                  <label className="mb-1 block text-sm font-medium text-gray-700">
                    Intro Section (HTML)
                  </label>
                  <RichTextEditor value={introHtml} onChange={setIntroHtml} placeholder="Short intro above body..." />
                </div>
                <div>
                  <label className="mb-1 block text-sm font-medium text-gray-700">
                    Main Body Copy (HTML — use H2/H3, not H1)
                  </label>
                  <RichTextEditor value={bodyHtml} onChange={setBodyHtml} placeholder="Detailed guide copy (600+ words recommended)..." />
                </div>
              </CardContent>
            </Card>

            {/* HowTo & Related Links */}
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <h3 className="text-base font-semibold text-gray-900">How-To Planning Steps (Optional JSON-LD)</h3>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => setHowto([...howto, { step: "", text: "" }])}
                >
                  <Plus className="h-4 w-4" /> Add Step
                </Button>
              </CardHeader>
              <CardContent className="space-y-3">
                {howto.length === 0 && (
                  <p className="text-sm text-gray-500">No How-To steps added yet.</p>
                )}
                {howto.map((item, idx) => (
                  <div key={idx} className="space-y-2 rounded-lg border border-gray-200 p-3">
                    <div className="flex items-center gap-2">
                      <Input
                        value={item.step}
                        onChange={(e) => {
                          const next = [...howto];
                          next[idx] = { ...next[idx], step: e.target.value };
                          setHowto(next);
                        }}
                        placeholder={`Step ${idx + 1} title`}
                      />
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={() => setHowto(howto.filter((_, i) => i !== idx))}
                      >
                        <Trash2 className="h-4 w-4 text-red-500" />
                      </Button>
                    </div>
                    <Textarea
                      rows={2}
                      value={item.text}
                      onChange={(e) => {
                        const next = [...howto];
                        next[idx] = { ...next[idx], text: e.target.value };
                        setHowto(next);
                      }}
                      placeholder="Step details..."
                    />
                  </div>
                ))}
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <h3 className="text-base font-semibold text-gray-900">Related Guides &amp; Internal Links</h3>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => setRelatedLinks([...relatedLinks, { title: "", url: "", type: "blog" }])}
                >
                  <Plus className="h-4 w-4" /> Add Link
                </Button>
              </CardHeader>
              <CardContent className="space-y-3">
                {relatedLinks.length === 0 && (
                  <p className="text-sm text-gray-500">Add internal links to related blogs or trek pages.</p>
                )}
                {relatedLinks.map((item, idx) => (
                  <div key={idx} className="grid gap-2 sm:grid-cols-12">
                    <div className="sm:col-span-5">
                      <Input
                        value={item.title}
                        onChange={(e) => {
                          const next = [...relatedLinks];
                          next[idx] = { ...next[idx], title: e.target.value };
                          setRelatedLinks(next);
                        }}
                        placeholder="Link title"
                      />
                    </div>
                    <div className="sm:col-span-6">
                      <Input
                        value={item.url}
                        onChange={(e) => {
                          const next = [...relatedLinks];
                          next[idx] = { ...next[idx], url: e.target.value };
                          setRelatedLinks(next);
                        }}
                        placeholder="/blog/kuari-pass-vs-kedarkantha..."
                      />
                    </div>
                    <div className="sm:col-span-1">
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={() => setRelatedLinks(relatedLinks.filter((_, i) => i !== idx))}
                      >
                        <Trash2 className="h-4 w-4 text-red-500" />
                      </Button>
                    </div>
                  </div>
                ))}
              </CardContent>
            </Card>
          </div>
        )}

        {/* TREKS TAB */}
        {activeTab === "treks" && (
          <div className="space-y-6">
            <Card>
              <CardHeader>
                <h3 className="text-base font-semibold text-gray-900">Dynamic Trek Filter Rules</h3>
              </CardHeader>
              <CardContent className="space-y-5">
                <div>
                  <label className="mb-2 block text-sm font-medium text-gray-700">
                    Best Season / Months
                  </label>
                  <div className="flex flex-wrap gap-2">
                    {MONTHS.map((m) => (
                      <button
                        key={m}
                        type="button"
                        onClick={() => toggleItem(seasons, setSeasons, m)}
                        className={`rounded-full border px-3 py-1 text-xs font-medium transition ${
                          seasons.includes(m)
                            ? "border-primary-600 bg-primary-50 text-primary-700"
                            : "border-gray-300 bg-white text-gray-700 hover:bg-gray-50"
                        }`}
                      >
                        {m}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="mb-2 block text-sm font-medium text-gray-700">Difficulty</label>
                  <div className="flex flex-wrap gap-2">
                    {DIFFICULTIES.map((d) => (
                      <button
                        key={d}
                        type="button"
                        onClick={() => toggleItem(difficulties, setDifficulties, d)}
                        className={`rounded-full border px-3 py-1 text-xs font-medium capitalize transition ${
                          difficulties.includes(d)
                            ? "border-primary-600 bg-primary-50 text-primary-700"
                            : "border-gray-300 bg-white text-gray-700 hover:bg-gray-50"
                        }`}
                      >
                        {d}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="grid gap-4 sm:grid-cols-4">
                  <div>
                    <label className="mb-1 block text-xs font-medium text-gray-700">Min Price (₹)</label>
                    <Input type="number" value={minPrice} onChange={(e) => setMinPrice(e.target.value)} />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium text-gray-700">Max Price (₹)</label>
                    <Input type="number" value={maxPrice} onChange={(e) => setMaxPrice(e.target.value)} />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium text-gray-700">Min Days</label>
                    <Input type="number" value={minDuration} onChange={(e) => setMinDuration(e.target.value)} />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium text-gray-700">Max Days</label>
                    <Input type="number" value={maxDuration} onChange={(e) => setMaxDuration(e.target.value)} />
                  </div>
                </div>

                <div className="grid gap-4 sm:grid-cols-3">
                  <div>
                    <label className="mb-1 block text-xs font-medium text-gray-700">
                      Location Keywords (comma-separated)
                    </label>
                    <Input
                      value={locationText}
                      onChange={(e) => setLocationText(e.target.value)}
                      placeholder="Uttarakhand, Rishikesh, Dehradun"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium text-gray-700">Pickup City</label>
                    <Input
                      value={pickupCity}
                      onChange={(e) => setPickupCity(e.target.value)}
                      placeholder="Dehradun / Rishikesh"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium text-gray-700">Sort Order</label>
                    <select
                      value={sortOrder || "display_order"}
                      onChange={(e) => setSortOrder(e.target.value as TrekFilter["sort"])}
                      className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                    >
                      <option value="display_order">Default / Best Sellers</option>
                      <option value="price_asc">Price: Low to High</option>
                      <option value="price_desc">Price: High to Low</option>
                      <option value="duration_asc">Duration: Shortest First</option>
                      <option value="rating_desc">Highest Rated</option>
                    </select>
                  </div>
                </div>

                <div className="w-48">
                  <label className="mb-1 block text-xs font-medium text-gray-700">
                    Min Treks (auto-noindex below this)
                  </label>
                  <Input
                    type="number"
                    min={0}
                    max={50}
                    value={minTreks}
                    onChange={(e) => setMinTreks(Number(e.target.value) || 0)}
                  />
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <h3 className="text-base font-semibold text-gray-900">Pin or Exclude Specific Treks</h3>
              </CardHeader>
              <CardContent className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="mb-2 block text-sm font-medium text-gray-700">
                    Pinned Treks (shown first, in order)
                  </label>
                  <div className="max-h-56 space-y-1 overflow-y-auto rounded-lg border border-gray-200 p-2">
                    {allTreks.map((t) => {
                      const checked = pinnedIds.includes(t.id);
                      return (
                        <label key={t.id} className="flex cursor-pointer items-center gap-2 rounded px-2 py-1 text-sm hover:bg-gray-50">
                          <input
                            type="checkbox"
                            checked={checked}
                            onChange={() =>
                              setPinnedIds(
                                checked ? pinnedIds.filter((id) => id !== t.id) : [...pinnedIds, t.id]
                              )
                            }
                          />
                          <span className="truncate">{t.name}</span>
                          <span className="ml-auto text-xs text-gray-400">₹{t.price}</span>
                        </label>
                      );
                    })}
                  </div>
                </div>

                <div>
                  <label className="mb-2 block text-sm font-medium text-gray-700">Excluded Treks</label>
                  <div className="max-h-56 space-y-1 overflow-y-auto rounded-lg border border-gray-200 p-2">
                    {allTreks.map((t) => {
                      const checked = excludedIds.includes(t.id);
                      return (
                        <label key={t.id} className="flex cursor-pointer items-center gap-2 rounded px-2 py-1 text-sm hover:bg-gray-50">
                          <input
                            type="checkbox"
                            checked={checked}
                            onChange={() =>
                              setExcludedIds(
                                checked ? excludedIds.filter((id) => id !== t.id) : [...excludedIds, t.id]
                              )
                            }
                          />
                          <span className="truncate">{t.name}</span>
                        </label>
                      );
                    })}
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Live Preview of Matching Treks */}
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <h3 className="text-base font-semibold text-gray-900">Live Matched Treks ({matchedTreks.length})</h3>
                {resolvingTreks && <Loader2 className="h-4 w-4 animate-spin text-gray-400" />}
              </CardHeader>
              <CardContent className="space-y-3">
                {pageType !== "custom" && matchedTreks.length < minTreks && (
                  <div className="flex items-start gap-2 rounded-lg border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900">
                    <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
                    <span>
                      Only <strong>{matchedTreks.length}</strong> trek(s) matched (minimum{" "}
                      <strong>{minTreks}</strong>). This page will automatically render{" "}
                      <code>noindex,follow</code> until enough treks match.
                    </span>
                  </div>
                )}
                {matchedTreks.length === 0 ? (
                  <p className="text-sm text-gray-500">
                    No published treks match the current filters or pinned IDs.
                  </p>
                ) : (
                  <div className="divide-y divide-gray-100 rounded-lg border border-gray-200">
                    {matchedTreks.map((t, i) => (
                      <div key={t.id} className="flex items-center justify-between px-3 py-2 text-sm">
                        <div>
                          <span className="mr-2 font-mono text-xs text-gray-400">#{i + 1}</span>
                          <span className="font-medium text-gray-900">{t.name}</span>
                          <span className="ml-2 text-xs text-gray-500">
                            {t.duration}D · {t.difficulty} · {t.location}
                          </span>
                        </div>
                        <div className="text-right text-xs">
                          <span className="font-semibold text-gray-900">₹{Math.round(t.price)}</span>
                          {t.next_batch && (
                            <span className="ml-2 text-green-700">Next: {t.next_batch.start_date}</span>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        )}

        {/* FAQS TAB */}
        {activeTab === "faqs" && (
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <h3 className="text-base font-semibold text-gray-900">FAQs (rendered as accordion + FAQPage JSON-LD)</h3>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => setFaqs([...faqs, { question: "", answer: "" }])}
              >
                <Plus className="h-4 w-4" /> Add FAQ
              </Button>
            </CardHeader>
            <CardContent className="space-y-4">
              {faqs.length === 0 && (
                <p className="text-sm text-gray-500">Add at least 3 FAQs for optimal SEO score.</p>
              )}
              {faqs.map((faq, idx) => (
                <div key={idx} className="space-y-2 rounded-lg border border-gray-200 p-4">
                  <div className="flex items-center gap-2">
                    <Input
                      value={faq.question}
                      onChange={(e) => {
                        const next = [...faqs];
                        next[idx] = { ...next[idx], question: e.target.value };
                        setFaqs(next);
                      }}
                      placeholder={`Question ${idx + 1}`}
                    />
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => setFaqs(faqs.filter((_, i) => i !== idx))}
                    >
                      <Trash2 className="h-4 w-4 text-red-500" />
                    </Button>
                  </div>
                  <Textarea
                    rows={3}
                    value={faq.answer}
                    onChange={(e) => {
                      const next = [...faqs];
                      next[idx] = { ...next[idx], answer: e.target.value };
                      setFaqs(next);
                    }}
                    placeholder="Clear, factual answer..."
                  />
                </div>
              ))}
            </CardContent>
          </Card>
        )}

        {/* SEO TAB */}
        {activeTab === "seo" && (
          <div className="space-y-6">
            <Card>
              <CardHeader>
                <h3 className="text-base font-semibold text-gray-900">Google Snippet Preview</h3>
              </CardHeader>
              <CardContent>
                <div className="rounded-xl border border-gray-200 bg-white p-4">
                  <p className="truncate text-xs text-gray-600">{effectiveCanonical}</p>
                  <p className="mt-1 text-lg font-medium text-blue-700">{effectiveMetaTitle}</p>
                  <p className="mt-1 line-clamp-2 text-sm text-gray-600">{effectiveMetaDesc}</p>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <h3 className="text-base font-semibold text-gray-900">SEO &amp; Structured Data Settings</h3>
              </CardHeader>
              <CardContent className="space-y-4">
                <div>
                  <label className="mb-1 block text-sm font-medium text-gray-700">Focus Keyword</label>
                  <Input
                    value={focusKeyword}
                    onChange={(e) => setFocusKeyword(e.target.value)}
                    placeholder="winter treks in uttarakhand"
                  />
                </div>

                <div>
                  <div className="mb-1 flex justify-between text-sm">
                    <label className="font-medium text-gray-700">Meta Title</label>
                    <span
                      className={`text-xs ${
                        metaTitle.length >= 30 && metaTitle.length <= 60 ? "text-green-600" : "text-amber-600"
                      }`}
                    >
                      {metaTitle.length} / 60 chars (target 30–60)
                    </span>
                  </div>
                  <Input
                    value={metaTitle}
                    onChange={(e) => setMetaTitle(e.target.value)}
                    placeholder="Winter Treks in Uttarakhand | Global Events"
                  />
                </div>

                <div>
                  <div className="mb-1 flex justify-between text-sm">
                    <label className="font-medium text-gray-700">Meta Description</label>
                    <span
                      className={`text-xs ${
                        metaDescription.length >= 120 && metaDescription.length <= 160
                          ? "text-green-600"
                          : "text-amber-600"
                      }`}
                    >
                      {metaDescription.length} / 160 chars (target 120–160)
                    </span>
                  </div>
                  <Textarea
                    rows={3}
                    value={metaDescription}
                    onChange={(e) => setMetaDescription(e.target.value)}
                    placeholder="120-160 character compelling summary..."
                  />
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label className="mb-1 block text-sm font-medium text-gray-700">
                      Canonical URL Override (optional)
                    </label>
                    <Input
                      value={canonicalUrl}
                      onChange={(e) => setCanonicalUrl(e.target.value)}
                      placeholder={`${PUBLIC_SITE_URL}/${slug || "slug"}`}
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-sm font-medium text-gray-700">Schema Type</label>
                    <select
                      value={schemaType}
                      onChange={(e) => setSchemaType(e.target.value)}
                      className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                    >
                      {SCHEMA_TYPES.map((s) => (
                        <option key={s} value={s}>
                          {s}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <div>
                  <label className="mb-1 block text-sm font-medium text-gray-700">
                    Open Graph Image (optional — falls back to Hero Image)
                  </label>
                  <ImageUpload value={ogImage} onChange={setOgImage} folder="seo-pages" />
                </div>

                <div>
                  <label className="mb-1 block text-sm font-medium text-gray-700">Last Reviewed At</label>
                  <Input
                    type="datetime-local"
                    value={lastReviewedAt}
                    onChange={(e) => setLastReviewedAt(e.target.value)}
                  />
                </div>

                <label className="flex items-center gap-2 text-sm text-gray-700">
                  <input
                    type="checkbox"
                    checked={noindex}
                    onChange={(e) => setNoindex(e.target.checked)}
                    className="h-4 w-4 rounded border-gray-300"
                  />
                  <span>Force <code>noindex</code> (hide this page from Google &amp; sitemap)</span>
                </label>

                <div>
                  <label className="mb-1 block text-sm font-medium text-gray-700">
                    Internal Notes (not rendered on public page)
                  </label>
                  <Textarea rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} />
                </div>
              </CardContent>
            </Card>
          </div>
        )}

        {/* REVISIONS TAB */}
        {activeTab === "revisions" && isEdit && (
          <Card>
            <CardHeader>
              <h3 className="text-base font-semibold text-gray-900 flex items-center gap-2">
                <History className="h-5 w-5" /> Saved Revisions
              </h3>
            </CardHeader>
            <CardContent className="space-y-2">
              {revisions.length === 0 ? (
                <p className="text-sm text-gray-500">No revisions recorded yet.</p>
              ) : (
                revisions.map((rev) => (
                  <div
                    key={rev.id}
                    className="flex items-center justify-between rounded-lg border border-gray-200 px-4 py-3 text-sm"
                  >
                    <div>
                      <p className="font-medium text-gray-900">
                        {String(rev.snapshot?.title || "Snapshot")} (/{String(rev.snapshot?.slug || "")})
                      </p>
                      <p className="text-xs text-gray-500">
                        {new Date(rev.created_at).toLocaleString()} · Status:{" "}
                        {String(rev.snapshot?.status || "")}
                      </p>
                    </div>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => handleRestoreRevision(rev.id)}
                    >
                      Restore
                    </Button>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        )}
      </div>

      {/* Right Sidebar */}
      <div className="space-y-6 lg:col-span-4">
        <Card>
          <CardHeader>
            <h3 className="text-base font-semibold text-gray-900">Publish</h3>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <label className="mb-1 block text-sm font-medium text-gray-700">Status</label>
              <select
                value={status}
                onChange={(e) => setStatus(e.target.value as "draft" | "published" | "archived")}
                className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
              >
                <option value="draft">Draft</option>
                <option value="published">Published</option>
                <option value="archived">Archived</option>
              </select>
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium text-gray-700">
                Publish Date (optional)
              </label>
              <Input
                type="datetime-local"
                value={publishedAt}
                onChange={(e) => setPublishedAt(e.target.value)}
              />
              <p className="mt-1 text-xs text-gray-500">
                Leave blank to publish immediately. Future dates delay visibility.
              </p>
            </div>

            <div className="flex flex-col gap-2 pt-2">
              <Button type="button" onClick={handleSave} disabled={saving}>
                {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
                {isEdit ? "Save Changes" : "Create SEO Page"}
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={handleLivePreview}
                disabled={previewLoading}
              >
                {previewLoading ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Eye className="h-4 w-4" />
                )}
                Live Preview &amp; Check Score
              </Button>
              {isEdit && status === "published" && slug && (
                <a
                  href={`${PUBLIC_SITE_URL}/${slug}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center justify-center gap-2 rounded-lg border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50"
                >
                  <ExternalLink className="h-4 w-4" /> View Live Page
                </a>
              )}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <h3 className="text-base font-semibold text-gray-900">SEO Score</h3>
            {score !== null && (
              <Badge variant={score >= 70 ? "success" : "warning"}>{score} / 100</Badge>
            )}
          </CardHeader>
          <CardContent className="space-y-3">
            {score !== null && score < 70 && (
              <p className="rounded-lg bg-amber-50 p-2.5 text-xs text-amber-800">
                Score is under 70. You can still save this page, or fix the items below.
              </p>
            )}
            {seoReport ? (
              <ul className="max-h-96 space-y-2 overflow-y-auto text-xs">
                {seoReport.checks.map((c) => (
                  <li key={c.id} className="flex items-start gap-2">
                    {c.passed ? (
                      <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-green-600" />
                    ) : (
                      <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-500" />
                    )}
                    <div>
                      <span className="font-medium text-gray-800">{c.label}</span>{" "}
                      <span className="text-gray-400">({c.points}/{c.max_points})</span>
                      <p className="text-gray-500">{c.detail}</p>
                    </div>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-gray-500">
                Click <strong>Live Preview &amp; Check Score</strong> or save to run all 17 SEO checks.
              </p>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Preview Modal */}
      {previewOpen && previewUrl && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4">
          <div className="flex h-[90vh] w-full max-w-6xl flex-col overflow-hidden rounded-2xl bg-white shadow-2xl">
            <div className="flex items-center justify-between border-b border-gray-200 px-4 py-3">
              <div className="flex items-center gap-3">
                <span className="font-semibold text-gray-900">Live Page Preview</span>
                <a
                  href={previewUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-xs font-medium text-primary-600 hover:underline"
                >
                  Open in new tab <ExternalLink className="h-3.5 w-3.5" />
                </a>
              </div>
              <div className="flex items-center gap-2">
                <Button type="button" variant="outline" size="sm" onClick={handleLivePreview}>
                  <RefreshCw className="h-3.5 w-3.5" /> Refresh
                </Button>
                <Button type="button" variant="outline" size="sm" onClick={() => setPreviewOpen(false)}>
                  <X className="h-4 w-4" />
                </Button>
              </div>
            </div>
            <iframe src={previewUrl} className="h-full w-full border-0" title="SEO Page Preview" />
          </div>
        </div>
      )}
    </div>
  );
}
