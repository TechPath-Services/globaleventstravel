import { getGoogleReviews } from '@/lib/api';

export interface LiveReviewSummary {
  ratingValue: number;
  reviewCount: number;
}

const CACHE_TTL_MS = 5 * 60 * 1000;
let cached: { expires: number; value: LiveReviewSummary | null } | null = null;

/**
 * Fetch real live Google Place rating summary from the backend API with a short
 * in-memory TTL cache. Returns null when live data is unavailable or non-positive
 * so callers never fabricate AggregateRating numbers.
 */
export async function getLiveGoogleReviewSummary(): Promise<LiveReviewSummary | null> {
  const now = Date.now();
  if (cached && cached.expires > now) {
    return cached.value;
  }

  try {
    const res = await getGoogleReviews();
    const ratingValue = typeof res?.rating === 'number' ? res.rating : null;
    const reviewCount = typeof res?.user_ratings_total === 'number' ? res.user_ratings_total : null;
    const value =
      ratingValue !== null &&
      Number.isFinite(ratingValue) &&
      ratingValue > 0 &&
      ratingValue <= 5 &&
      reviewCount !== null &&
      Number.isFinite(reviewCount) &&
      reviewCount > 0
        ? { ratingValue, reviewCount: Math.round(reviewCount) }
        : null;
    cached = { expires: now + CACHE_TTL_MS, value };
    return value;
  } catch {
    if (cached) return cached.value;
    return null;
  }
}
