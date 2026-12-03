import type { VisibleFaq } from '@/lib/markdown';

export interface BlogArticleSource {
  title?: string | null;
  slug?: string | null;
  excerpt?: string | null;
  metaDescription?: string | null;
  meta_description?: string | null;
  publishDate?: string | null;
  publish_date?: string | null;
  publishedAt?: string | null;
  published_at?: string | null;
  updatedAt?: string | null;
  updated_at?: string | null;
  updatedDate?: string | null;
  updated_date?: string | null;
  createdAt?: string | null;
  created_at?: string | null;
  featuredImage?: string | null;
  featured_image?: string | null;
}

export interface BlogArticleOptions {
  origin: string;
  publisherName: string;
  /** Absolute canonical URL of this post. */
  canonicalUrl: string;
  imageUrl?: string | null;
  imageWidth?: number | null;
  imageHeight?: number | null;
  faqs?: VisibleFaq[] | null;
}

export interface BlogArticleTimes {
  /** Calendar publish date, or a full timestamp when that is all we have. */
  datePublished?: string;
  dateModified?: string;
  /** Open Graph article:published_time. */
  publishedTime?: string;
  /** Open Graph article:modified_time. */
  modifiedTime?: string;
}

function firstValue(...values: Array<string | null | undefined>): string {
  for (const value of values) {
    const trimmed = value?.trim();
    if (trimmed) return trimmed;
  }
  return '';
}

function hasTime(value: string): boolean {
  return /T\d{2}:\d{2}/.test(value);
}

function hasZone(value: string): boolean {
  return /[zZ]$|[+-]\d{2}:?\d{2}$/.test(value);
}

/** Date-only stays date-only. Naive timestamps are UTC, matching the API. */
export function toIsoTimestamp(value: string | null | undefined): string | undefined {
  const trimmed = value?.trim() || '';
  if (!trimmed) return undefined;
  if (/^\d{4}-\d{2}-\d{2}$/.test(trimmed)) return trimmed;
  const normalised = hasTime(trimmed) && !hasZone(trimmed) ? `${trimmed}Z` : trimmed;
  const date = new Date(normalised);
  if (Number.isNaN(date.getTime())) return undefined;
  if (!hasTime(trimmed)) {
    const match = /^(\d{4}-\d{2}-\d{2})/.exec(trimmed);
    return match?.[1];
  }
  return date.toISOString();
}

function dateOnly(value: string | undefined): string | undefined {
  if (!value) return undefined;
  const match = /^(\d{4}-\d{2}-\d{2})/.exec(value);
  return match?.[1] ?? value;
}

export function blogArticleTimes(post: BlogArticleSource): BlogArticleTimes {
  const calendarRaw = firstValue(post.publishDate, post.publish_date);
  const timestampRaw = firstValue(
    post.publishedAt,
    post.published_at,
    post.createdAt,
    post.created_at,
  );
  const publishedStamp = toIsoTimestamp(timestampRaw || calendarRaw);
  const datePublished = dateOnly(toIsoTimestamp(calendarRaw) || publishedStamp);
  const publishedTime = hasTime(timestampRaw) ? publishedStamp : datePublished;

  const modifiedRaw = firstValue(
    post.updatedAt,
    post.updated_at,
    post.updatedDate,
    post.updated_date,
    timestampRaw,
    calendarRaw,
  );
  const modifiedStamp = toIsoTimestamp(modifiedRaw) || datePublished;

  return {
    datePublished,
    dateModified: modifiedStamp,
    publishedTime,
    modifiedTime: modifiedStamp,
  };
}

function absoluteUrl(origin: string, value?: string | null): string | undefined {
  if (!value?.trim()) return undefined;
  try {
    return new URL(value, origin).href;
  } catch {
    return undefined;
  }
}

function visibleFaqs(faqs: VisibleFaq[] | null | undefined): VisibleFaq[] {
  return (faqs ?? [])
    .map((faq) => ({
      question: faq.question.replace(/\s+/g, ' ').trim(),
      answer: faq.answer.replace(/\s+/g, ' ').trim(),
    }))
    .filter((faq) => faq.question && faq.answer);
}

/**
 * Article, BreadcrumbList, and FAQPage when the post renders visible Q&As.
 * Author and publisher are the organisation, not the admin byline.
 */
export function blogStructuredData(post: BlogArticleSource, options: BlogArticleOptions) {
  const origin = options.origin.replace(/\/$/, '');
  const times = blogArticleTimes(post);
  const headline = (post.title || '').trim();
  const description = firstValue(post.metaDescription, post.meta_description, post.excerpt);
  const imageUrl = absoluteUrl(origin, options.imageUrl || post.featuredImage || post.featured_image);
  const width = options.imageWidth;
  const height = options.imageHeight;
  const image =
    imageUrl && width && height && width > 0 && height > 0
      ? { '@type': 'ImageObject', url: imageUrl, width, height }
      : imageUrl;

  const publisher = {
    '@type': 'Organization',
    name: options.publisherName,
    url: origin,
    logo: {
      '@type': 'ImageObject',
      url: new URL('/logo.webp', origin).href,
    },
  };

  const article: Record<string, unknown> = {
    '@type': 'Article',
    headline,
    mainEntityOfPage: options.canonicalUrl,
    author: {
      '@type': 'Organization',
      name: options.publisherName,
      url: origin,
    },
    publisher,
  };
  if (description) article.description = description;
  if (image) article.image = image;
  if (times.datePublished) article.datePublished = times.datePublished;
  if (times.dateModified) article.dateModified = times.dateModified;

  const graph: Record<string, unknown>[] = [
    article,
    {
      '@type': 'BreadcrumbList',
      itemListElement: [
        { '@type': 'ListItem', position: 1, name: 'Home', item: new URL('/', origin).href },
        { '@type': 'ListItem', position: 2, name: 'Blog', item: new URL('/blog', origin).href },
        { '@type': 'ListItem', position: 3, name: headline, item: options.canonicalUrl },
      ],
    },
  ];

  const faqs = visibleFaqs(options.faqs);
  if (faqs.length > 0) {
    graph.push({
      '@type': 'FAQPage',
      mainEntity: faqs.map((faq) => ({
        '@type': 'Question',
        name: faq.question,
        acceptedAnswer: { '@type': 'Answer', text: faq.answer },
      })),
    });
  }

  return { '@context': 'https://schema.org', '@graph': graph };
}
