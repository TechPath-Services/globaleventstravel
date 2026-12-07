import { apiClient, handleApiError } from "@/lib/api-client";

export interface SiteSettings {
  id: number;
  company_name: string;
  tagline: string | null;
  description: string | null;
  url: string | null;
  email: string;
  phone: string;
  address: string | null;
  facebook_url: string | null;
  instagram_url: string | null;
  twitter_url: string | null;
  youtube_url: string | null;
  website_widget_script: string | null;
}

export interface SiteSettingsUpdate {
  company_name?: string;
  tagline?: string | null;
  description?: string | null;
  url?: string | null;
  email?: string;
  phone?: string;
  address?: string | null;
  facebook_url?: string | null;
  instagram_url?: string | null;
  twitter_url?: string | null;
  youtube_url?: string | null;
  website_widget_script?: string | null;
}

export interface FormWebhookSettings {
  url: string | null;
  enabled: boolean;
  secret_configured: boolean;
}

export interface FormWebhookUpdate {
  url?: string | null;
  enabled?: boolean;
  secret?: string | null;
}

export interface FormWebhookTestResult {
  ok: boolean;
  status_code: number | null;
  error: string | null;
  idempotency_key: string;
}

export interface FormWebhookDelivery {
  id: number;
  form_id: string;
  event_type: string;
  status: string;
  attempts: number;
  last_status_code: number | null;
  last_error: string | null;
  created_at: string | null;
  next_attempt_at: string | null;
}

export const formWebhookService = {
  async get(): Promise<FormWebhookSettings> {
    try {
      const response = await apiClient.get<FormWebhookSettings>("/api/v1/form-webhook");
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  async update(data: FormWebhookUpdate): Promise<FormWebhookSettings> {
    try {
      const response = await apiClient.put<FormWebhookSettings>("/api/v1/form-webhook", data);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  async sendTest(): Promise<FormWebhookTestResult> {
    try {
      const response = await apiClient.post<FormWebhookTestResult>(
        "/api/v1/form-webhook/test",
        {}
      );
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  async deliveries(): Promise<FormWebhookDelivery[]> {
    try {
      const response = await apiClient.get<FormWebhookDelivery[]>(
        "/api/v1/form-webhook/deliveries"
      );
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
};

export const settingsService = {
  async get(): Promise<SiteSettings> {
    try {
      const response = await apiClient.get<SiteSettings>("/api/v1/site-settings");
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  async update(data: SiteSettingsUpdate): Promise<SiteSettings> {
    try {
      const response = await apiClient.put<SiteSettings>(
        "/api/v1/site-settings",
        data
      );
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
};
