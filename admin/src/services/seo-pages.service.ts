import { apiClient, handleApiError } from "@/lib/api-client";

export interface TrekFilter {
  seasons?: string[];
  difficulties?: string[];
  min_price?: number | null;
  max_price?: number | null;
  min_duration?: number | null;
  max_duration?: number | null;
  location_contains?: string[];
  pickup_city?: string | null;
  sort?: "display_order" | "price_asc" | "price_desc" | "duration_asc" | "rating_desc";
}

export interface SeoFaqItem {
  question: string;
  answer: string;
}

export interface SeoHowToItem {
  step: string;
  text: string;
}

export interface SeoRelatedLinkItem {
  title: string;
  url: string;
  type?: string | null;
}

export interface ResolvedTrekBatch {
  id: number;
  start_date: string;
  end_date: string;
  total_seats: number;
  booked_seats: number;
  available_seats: number;
  price_override?: number | null;
}

export interface ResolvedTrek {
  id: number;
  name: string;
  slug: string;
  short_description?: string | null;
  difficulty: string;
  duration: number;
  max_altitude: number;
  price: number;
  featured_image?: string | null;
  location: string;
  pickup_city?: string | null;
  best_season: string[];
  next_batch?: ResolvedTrekBatch | null;
  upcoming_batches_count: number;
}

export interface SeoCheckItem {
  id: string;
  label: string;
  passed: boolean;
  points: number;
  max_points: number;
  detail: string;
}

export interface SeoReportResponse {
  score: number;
  passed: boolean;
  warning?: string | null;
  checks: SeoCheckItem[];
}

export interface SeoPageListItem {
  id: number;
  slug: string;
  page_type: string;
  title: string;
  h1?: string | null;
  answer_summary?: string | null;
  hero_image?: string | null;
  status: "draft" | "published" | "archived";
  noindex: boolean;
  seo_score?: number | null;
  published_at?: string | null;
  updated_at: string;
  created_at: string;
}

export interface SeoPagePayload {
  title: string;
  slug: string;
  page_type: string;
  h1?: string | null;
  subtitle?: string | null;
  hero_image?: string | null;
  hero_image_alt?: string | null;
  answer_summary?: string | null;
  intro_html?: string | null;
  body_html?: string | null;
  howto?: SeoHowToItem[] | null;
  trek_filter?: TrekFilter | null;
  pinned_trek_ids?: number[] | null;
  excluded_trek_ids?: number[] | null;
  min_treks: number;
  faqs?: SeoFaqItem[] | null;
  related_links?: SeoRelatedLinkItem[] | null;
  departure_city_id?: number | null;
  meta_title?: string | null;
  meta_description?: string | null;
  focus_keyword?: string | null;
  canonical_url?: string | null;
  og_image?: string | null;
  noindex: boolean;
  schema_type: string;
  status: "draft" | "published" | "archived";
  published_at?: string | null;
  last_reviewed_at?: string | null;
  notes?: string | null;
}

export interface SeoPage extends SeoPagePayload {
  id: number;
  seo_score?: number | null;
  author_id?: number | null;
  created_at: string;
  updated_at: string;
}

export interface SeoPageRevision {
  id: number;
  page_id: number;
  author_id?: number | null;
  snapshot: Record<string, unknown>;
  created_at: string;
}

export interface SlugCheckResponse {
  slug: string;
  available: boolean;
  reason?: string | null;
}

export interface PreviewSessionResponse {
  token: string;
  expires_at: string;
  seo: SeoReportResponse;
  matching_treks_count: number;
}

export interface MarkdownImportPreviewResponse {
  fields: Record<string, unknown>;
  warnings: string[];
  errors: string[];
  slug_available: boolean;
  slug_conflict_reason?: string | null;
  seo: SeoReportResponse;
}

export interface SeoRedirect {
  id: number;
  source_path: string;
  target_url: string;
  status_code: number;
  is_active: boolean;
  notes?: string | null;
  created_at: string;
  updated_at: string;
}

export const seoPagesService = {
  async list(params?: {
    skip?: number;
    limit?: number;
    status?: string;
    page_type?: string;
    search?: string;
  }): Promise<{ items: SeoPageListItem[]; total: number; skip: number; limit: number }> {
    try {
      const res = await apiClient.get("/api/v1/seo-pages/admin/list", { params });
      return res.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  async getById(id: number): Promise<SeoPage> {
    try {
      const res = await apiClient.get(`/api/v1/seo-pages/admin/${id}`);
      return res.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  async create(data: SeoPagePayload): Promise<SeoPage> {
    try {
      const res = await apiClient.post("/api/v1/seo-pages", data);
      return res.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  async update(id: number, data: Partial<SeoPagePayload>): Promise<SeoPage> {
    try {
      const res = await apiClient.put(`/api/v1/seo-pages/${id}`, data);
      return res.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  async remove(id: number): Promise<void> {
    try {
      await apiClient.delete(`/api/v1/seo-pages/${id}`);
    } catch (error) {
      throw handleApiError(error);
    }
  },

  async checkSlug(slug: string, exclude_page_id?: number): Promise<SlugCheckResponse> {
    try {
      const res = await apiClient.post("/api/v1/seo-pages/check-slug", {
        slug,
        exclude_page_id,
      });
      return res.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  async resolveTreks(data: {
    trek_filter?: TrekFilter | null;
    pinned_trek_ids?: number[] | null;
    excluded_trek_ids?: number[] | null;
  }): Promise<ResolvedTrek[]> {
    try {
      const res = await apiClient.post("/api/v1/seo-pages/resolve-treks", data);
      return res.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  async createPreview(data: SeoPagePayload & { token?: string | null }): Promise<PreviewSessionResponse> {
    try {
      const res = await apiClient.post("/api/v1/seo-pages/preview", data);
      return res.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  async getSeoReport(id: number): Promise<SeoReportResponse> {
    try {
      const res = await apiClient.get(`/api/v1/seo-pages/admin/${id}/seo-report`);
      return res.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  async listRevisions(id: number): Promise<SeoPageRevision[]> {
    try {
      const res = await apiClient.get(`/api/v1/seo-pages/admin/${id}/revisions`);
      return res.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  async restoreRevision(id: number, revId: number): Promise<SeoPage> {
    try {
      const res = await apiClient.post(
        `/api/v1/seo-pages/admin/${id}/revisions/${revId}/restore`
      );
      return res.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  async previewMarkdownImport(markdown: string): Promise<MarkdownImportPreviewResponse> {
    try {
      const res = await apiClient.post("/api/v1/seo-pages/import-markdown/preview", { markdown });
      return res.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  async importMarkdown(markdown: string, overwrite = false): Promise<SeoPage> {
    try {
      const res = await apiClient.post("/api/v1/seo-pages/import-markdown", {
        markdown,
        overwrite,
      });
      return res.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
};

export const seoRedirectsService = {
  async list(): Promise<SeoRedirect[]> {
    try {
      const res = await apiClient.get("/api/v1/seo-redirects");
      return res.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  async create(data: {
    source_path: string;
    target_url: string;
    status_code?: number;
    is_active?: boolean;
    notes?: string;
  }): Promise<SeoRedirect> {
    try {
      const res = await apiClient.post("/api/v1/seo-redirects", data);
      return res.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  async update(
    id: number,
    data: Partial<{
      source_path: string;
      target_url: string;
      status_code: number;
      is_active: boolean;
      notes: string | null;
    }>
  ): Promise<SeoRedirect> {
    try {
      const res = await apiClient.put(`/api/v1/seo-redirects/${id}`, data);
      return res.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  async remove(id: number): Promise<void> {
    try {
      await apiClient.delete(`/api/v1/seo-redirects/${id}`);
    } catch (error) {
      throw handleApiError(error);
    }
  },
};
