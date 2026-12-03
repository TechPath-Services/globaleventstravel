import { blogApi } from '@/lib/api';
import type { BlogPost } from '@/lib/types';

import { kuariCorrectedSlug } from './redirects';

const CACHE_MS = 60_000;

const publishedCache = new Map<string, { published: boolean; at: number }>();

function isPublicMatch(post: BlogPost | null | undefined, slug: string): boolean {
  if (!post?.slug || post.slug.toLowerCase() !== slug.toLowerCase()) return false;
  return post.status !== 'draft' && post.status !== 'archived';
}

/** True when a public post is already published at this exact slug. */
export async function isPublishedBlogSlug(slug: string): Promise<boolean> {
  const key = slug.trim().toLowerCase();
  if (!key) return false;
  const cached = publishedCache.get(key);
  if (cached && Date.now() - cached.at < CACHE_MS) return cached.published;

  let published = false;
  try {
    const post = await blogApi.getPostBySlug(key);
    published = isPublicMatch(post, key);
  } catch {
    published = false;
  }
  publishedCache.set(key, { published, at: Date.now() });
  return published;
}

/**
 * Corrected "kuari" slugs that are already published.
 * Pass the typo slugs (or any slugs); ones without a kauri typo are ignored.
 */
export async function publishedKuariSlugSet(
  slugs: Array<string | null | undefined>,
): Promise<Set<string>> {
  const candidates = [
    ...new Set(
      slugs
        .map((slug) => kuariCorrectedSlug(slug))
        .filter((slug): slug is string => Boolean(slug)),
    ),
  ];
  const published = new Set<string>();
  await Promise.all(
    candidates.map(async (slug) => {
      if (await isPublishedBlogSlug(slug)) published.add(slug);
    }),
  );
  return published;
}
