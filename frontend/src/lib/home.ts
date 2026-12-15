import { api } from './api';

export interface HomeTrekCard {
  id: number;
  slug: string;
  name: string;
  location: string;
  short_description?: string | null;
  difficulty: string;
  duration_days: number;
  max_altitude_m: number;
  distance_km?: number | null;
  best_season: string[];
  price_from: number;
  image?: string | null;
  best_seller: boolean;
  rating: number;
  review_count: number;
}

export interface HomeExpeditionCard {
  id: number;
  slug: string;
  name: string;
  level: string;
  location: string;
  short_description: string;
  image?: string | null;
  duration_days: number;
  summit_altitude_m: number;
  group_size_min: number;
  group_size_max: number;
  rating: number;
  review_count: number;
  price_from: number;
}

export interface HomeDestination {
  name: string;
  trek_count: number;
  image?: string | null;
}

export interface HomeCityCard {
  slug: string;
  name: string;
  trek_count: number;
  featured_trek?: HomeTrekCard | null;
  route_stops: string[];
  travel_note?: string | null;
}

export interface HomeStat {
  value: string;
  label: string;
}

export interface HomePayload {
  hero: {
    badge?: string | null;
    title?: string | null;
    subtitle?: string | null;
    image_url?: string | null;
    primary_cta_label: string;
    primary_cta_url: string;
    secondary_cta_label: string;
    secondary_cta_url: string;
    lead_form: {
      title: string;
      subtitle: string;
      cta_text: string;
      privacy_text: string;
      success_message: string;
    };
    trek_options: { slug: string; name: string }[];
  };
  stats: HomeStat[];
  departure_cities: HomeCityCard[];
  featured_treks: HomeTrekCard[];
  destinations: HomeDestination[];
  budget_treks: HomeTrekCard[];
  expeditions: HomeExpeditionCard[];
  coming_soon?: { title: string; body: string; image_url?: string | null } | null;
  show_coming_soon: boolean;
  cta: {
    title: string;
    subtitle: string;
    primary_label: string;
    primary_url: string;
    secondary_label: string;
    secondary_url: string;
    image_url?: string | null;
  };
  reviews: {
    items: {
      author_name: string;
      initial: string;
      rating: number;
      text: string;
      relative_time?: string | null;
    }[];
    average_rating?: number | null;
    total_reviews: number;
    recommend_pct?: number | null;
    google_review_url?: string | null;
  };
}

export interface HomeCityListing {
  slug: string;
  name: string;
  total: number;
  limit: number;
  offset: number;
  treks: HomeTrekCard[];
  cities: { slug: string; name: string }[];
}

const MONTHS: Record<string, string> = {
  january: 'Jan',
  february: 'Feb',
  march: 'Mar',
  april: 'Apr',
  may: 'May',
  june: 'Jun',
  july: 'Jul',
  august: 'Aug',
  september: 'Sep',
  october: 'Oct',
  november: 'Nov',
  december: 'Dec',
};

export function formatSeason(values: string[] | null | undefined): string {
  if (!values?.length) return '';
  return values
    .map((value) => {
      const key = value.trim().toLowerCase();
      return MONTHS[key] ?? value.trim();
    })
    .filter(Boolean)
    .join(' · ');
}

export function formatInr(amount: number): string {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(amount);
}

export function formatAltitude(meters: number): string {
  if (!meters) return '—';
  return `${new Intl.NumberFormat('en-IN').format(meters)} m`;
}

export function formatDistance(km: number | null | undefined): string {
  if (km == null || Number.isNaN(km)) return '—';
  return `${Number.isInteger(km) ? km : km} km`;
}

export function difficultyLabel(value: string): string {
  if (!value) return '';
  return value.charAt(0).toUpperCase() + value.slice(1);
}

export async function getHome(): Promise<HomePayload | null> {
  try {
    return await api.get<HomePayload>('/home');
  } catch (error) {
    console.error('Failed to load homepage:', error);
    return null;
  }
}

export async function getCityListing(slug: string): Promise<HomeCityListing | null> {
  try {
    return await api.get<HomeCityListing>(`/home/cities/${encodeURIComponent(slug)}?limit=60`);
  } catch (error) {
    console.error(`Failed to load treks from ${slug}:`, error);
    return null;
  }
}
