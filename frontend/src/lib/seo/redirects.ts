/**
 * Permanent redirects for legacy WordPress URLs, trailing slashes, short trek
 * aliases, and thin Kedarkantha deal posts. Those posts still exist in the
 * database; the redirect map wins over the blog route, and the same slugs are
 * dropped from the sitemap, blog listings, and related-guide blocks.
 */

/**
 * Published deal posts that 301 to the Kedarkantha trek.
 * Code list on purpose: do not unpublish or delete the rows.
 */
export const REDIRECTED_BLOG_SLUGS = [
  'unbelievable-kedarkantha-trek-deals-you-cant-resist',
  'book-your-ultimate-winter-escape-kedarkantha-trek-discounts',
  'ready-for-adventure-kedarkantha-trek-packages-on-sale-now',
  'score-big-savings-on-kedarkantha-trek-gear-today',
  'last-minute-kedarkantha-booking-tips-tricks',
  'kedarkantha-trek-made-affordable-best-budget-options',
  'discover-hidden-discounts-on-kedarkantha-trek-tours',
  'exclusive-offers-on-guided-kedarkantha-expeditions',
  'secure-your-spot-highest-rated-kedarkantha-trek-packages',
  'book-kedarkantha-trek-now-and-receive-surprise-perks',
  'ultimate-kedarkantha-trek-bundle-deals-just-for-you',
  'kedarkantha-trekking-essentials-buy-now-save-big',
] as const;

/**
 * Overlapping Kasol-Kheerganga, fitness and summer-list blog posts that were merged
 * into one surviving guide each (approved 2 January 2027). Each retired slug 301s
 * straight to its survivor. The rows stay in the database; these slugs are also
 * dropped from the sitemap, blog listings, and related-guide blocks.
 */
export const MERGED_BLOG_REDIRECTS: Record<string, string> = {
  'book-your-dream-kheerganga-trek-insider-secrets-to-save-big': 'navigate-the-market-where-to-find-kasol-kheerganga-trek-packages-that-wont-break-the-bank',
  'discover-the-best-times-to-buy-kasol-kheerganga-trek-packages-for-huge-savings': 'navigate-the-market-where-to-find-kasol-kheerganga-trek-packages-that-wont-break-the-bank',
  'how-to-book-the-most-affordable-kasol-kheerganga-trek-package-insider-tips': 'navigate-the-market-where-to-find-kasol-kheerganga-trek-packages-that-wont-break-the-bank',
  'kheerganga-masterclass-score-these-trek-discounts-before-theyre-gone': 'navigate-the-market-where-to-find-kasol-kheerganga-trek-packages-that-wont-break-the-bank',
  'kheerganga-trek-on-a-budget-10-deals-you-need-to-grab-today': 'navigate-the-market-where-to-find-kasol-kheerganga-trek-packages-that-wont-break-the-bank',
  'limited-time-offer-best-kheerganga-trek-packages-you-shouldnt-miss': 'navigate-the-market-where-to-find-kasol-kheerganga-trek-packages-that-wont-break-the-bank',
  'the-secret-to-finding-hidden-discounts-on-kasol-kheerganga-trek-deals': 'navigate-the-market-where-to-find-kasol-kheerganga-trek-packages-that-wont-break-the-bank',
  'why-booking-your-kasol-kheerganga-trek-now-could-save-you-money': 'navigate-the-market-where-to-find-kasol-kheerganga-trek-packages-that-wont-break-the-bank',
  'the-surprising-truth-about-trekking-packages-what-to-look-for-on-your-kasol-kheerganga-trip': 'kasol-kheerganga-trek-for-beginners-how-to-snag-the-best-beginner-friendly-packages',
  'the-ultimate-comparison-guide-choose-the-perfect-kasol-kheerganga-trek-option': 'kasol-kheerganga-trek-for-beginners-how-to-snag-the-best-beginner-friendly-packages',
  'beat-the-rush-how-to-secure-your-spot-on-the-kasol-kheerganga-trail-today': 'step-by-step-guide-to-planning-your-kasol-kheerganga-trek-adventure-start-here',
  'kasol-kheerganga-trek-how-to-skip-the-crowds-with-our-top-booking-strategies': 'step-by-step-guide-to-planning-your-kasol-kheerganga-trek-adventure-start-here',
  'ready-to-trek-dont-forget-these-crucial-kasol-kheerganga-bookings-steps': 'step-by-step-guide-to-planning-your-kasol-kheerganga-trek-adventure-start-here',
  'get-ready-for-an-epic-journey-essential-guide-to-kheerganga-trek-tours': 'kheerganga-trek-from-kasol-route-hot-springs-cost',
  'transform-your-weekend-with-an-insane-kheerganga-trek-adventure': 'kheerganga-trek-from-kasol-route-hot-springs-cost',
  'unlock-the-ultimate-hiking-experience-with-these-kheerganga-lodging-tips': 'fall-in-love-with-kheerganga-how-to-book-your-stay-at-these-cozy-lodges',
  'find-the-best-deals-on-kheerganga-trekking-gear': 'upgrade-your-trek-where-to-buy-the-best-budget-equipment-for-kasol-kheerganga',
  'kheerganga-trek-7-secret-packing-hacks-you-cant-forget': 'upgrade-your-trek-where-to-buy-the-best-budget-equipment-for-kasol-kheerganga',
  'unlock-the-ultimate-kasol-kheerganga-trek-gear-checklist-you-didnt-know-you-needed': 'upgrade-your-trek-where-to-buy-the-best-budget-equipment-for-kasol-kheerganga',
  'essential-tips-for-high-bmi-explorers': 'ultimate-fitness-guide-for-trekkers-from-beginner-trails-to-experienced',
  'best-summer-treks-india-2025': 'top-5-summer-treks-of-india-2024',
};

const MERGED_BLOG_SLUGS = Object.keys(MERGED_BLOG_REDIRECTS);

const REDIRECTED_BLOG_SLUG_SET = new Set<string>([
  ...REDIRECTED_BLOG_SLUGS,
  ...MERGED_BLOG_SLUGS,
]);

export const KEDARKANTHA_DEAL_REDIRECT_TARGET = '/treks/kedarkantha';

export function isRedirectedBlogSlug(slug: string | null | undefined): boolean {
  const key = (slug || '').trim().toLowerCase();
  return key.length > 0 && REDIRECTED_BLOG_SLUG_SET.has(key);
}

/**
 * Older Kuari Pass guides were published with "kauri" in the slug.
 * The corrected slug is the same string with that typo spelled "kuari".
 * Returns null when the slug has nothing to correct.
 *
 * A 301 is applied only when a published post already uses the corrected
 * slug. This helper does not decide that; callers check the API (or the
 * sitemap's published slug set) first. Until that post exists, the typo
 * URL stays canonical and is still served. Slugs are renamed in the admin,
 * not by a seed or database script.
 */
export function kuariCorrectedSlug(slug: string | null | undefined): string | null {
  const key = (slug || '').trim().toLowerCase();
  if (!key.includes('kauri')) return null;
  const corrected = key.replace(/kauri/g, 'kuari');
  if (corrected === key || !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(corrected)) return null;
  return corrected;
}

/** Published slugs are matched case-insensitively. */
export function canonicalBlogSlug(slug: string, publishedSlugs: ReadonlySet<string>): string {
  const original = (slug || '').trim();
  const corrected = kuariCorrectedSlug(original);
  if (!corrected) return original;
  for (const published of publishedSlugs) {
    if (published.trim().toLowerCase() === corrected) return corrected;
  }
  return original;
}

export function preferCanonicalPosts<T extends { slug?: string | null }>(
  posts: T[],
  publishedSlugs: ReadonlySet<string>,
): T[] {
  const seen = new Set<string>();
  const canonicalPosts: T[] = [];
  for (const post of posts) {
    const slug = canonicalBlogSlug(post.slug || '', publishedSlugs);
    const key = slug.toLowerCase();
    if (!key || seen.has(key)) continue;
    seen.add(key);
    canonicalPosts.push(slug === post.slug ? post : { ...post, slug });
  }
  return canonicalPosts;
}

const BLOG_SLUG_IN_HREF = /\/blog\/([a-z0-9-]*kauri[a-z0-9-]*)/gi;

/** Kauri blog slugs linked from markdown or HTML. */
export function kauriSlugsInHtml(html: string): string[] {
  const slugs = new Set<string>();
  for (const match of html.matchAll(BLOG_SLUG_IN_HREF)) {
    const slug = match[1]?.toLowerCase();
    if (slug) slugs.add(slug);
  }
  return [...slugs];
}

function canonicalBlogHref(href: string, publishedSlugs: ReadonlySet<string>): string | null {
  let url: URL;
  try {
    url = new URL(href, 'https://globaleventstravels.com');
  } catch {
    return null;
  }

  const absolute = /^https?:\/\//i.test(href);
  const host = url.hostname.replace(/^www\./, '');
  if (absolute && host !== 'globaleventstravels.com') return null;

  const match = /^\/blog\/([a-z0-9-]+)\/?$/i.exec(url.pathname);
  if (!match) return null;
  const canonical = canonicalBlogSlug(decodeURIComponent(match[1]), publishedSlugs);
  if (canonical.toLowerCase() === match[1].toLowerCase()) return null;

  url.pathname = `/blog/${canonical}`;
  if (!absolute) return `${url.pathname}${url.search}${url.hash}`;
  return url.href;
}

/** Point in-body blog links at the corrected slug when that post is published. */
export function rewriteKauriBlogHrefs(html: string, publishedSlugs: ReadonlySet<string>): string {
  return html.replace(/href=(["'])([^"']+)\1/gi, (full, quote: string, href: string) => {
    const updated = canonicalBlogHref(href, publishedSlugs);
    if (!updated) return full;
    return `href=${quote}${updated}${quote}`;
  });
}

const KEDARKANTHA_DEAL_REDIRECTS: Record<string, string> = Object.fromEntries(
  REDIRECTED_BLOG_SLUGS.map((slug) => [`/blog/${slug}`, KEDARKANTHA_DEAL_REDIRECT_TARGET]),
);

const MERGED_BLOG_PATH_REDIRECTS: Record<string, string> = Object.fromEntries(
  Object.entries(MERGED_BLOG_REDIRECTS).map(([slug, target]) => [`/blog/${slug}`, `/blog/${target}`]),
);

/** Short or mistyped trek paths -> the published slug. */
export const TREK_ALIAS_REDIRECTS: Record<string, string> = {
  '/treks/kuari-pass': '/treks/kuari-pass-trek',
  '/treks/kuari-pass-trekt': '/treks/kuari-pass-trek',
  '/treks/sar-pass': '/treks/sar-pass-trek',
  '/treks/kedarkantha-trek': '/treks/kedarkantha',
};

/**
 * Exact paths (lowercase, no trailing slash).
 * Includes legacy WordPress URLs and thin deal posts that are still published.
 */
export const LEGACY_EXACT_REDIRECTS: Record<string, string> = {
  ...TREK_ALIAS_REDIRECTS,
  ...KEDARKANTHA_DEAL_REDIRECTS,
  ...MERGED_BLOG_PATH_REDIRECTS,
  '/wp-content/uploads/2024/10/kedarkantha-get.pdf': '/treks/kedarkantha',
  '/wp-content/uploads/2024/10/kuari-pass-trek-get.pdf': '/treks/kuari-pass-trek',
  '/tag/kheerganga-lodging-tips':
    '/blog/fall-in-love-with-kheerganga-how-to-book-your-stay-at-these-cozy-lodges',
  '/blog/best-budget-himalayan-treks-under-10000-in-2026':
    '/blog/budget-himalayan-treks-under-10000-2026',
  '/blog/13-best-summer-treks-in-india-for-2025-perfect-for-nature-lovers-thrill-seekers':
    '/blog/top-5-summer-treks-of-india-2024',
};

/** Published trek slugs the alias map must point at. Checked against sitemap entries in tests. */
export const TREK_ALIAS_TARGET_SLUGS = ['kuari-pass-trek', 'sar-pass-trek', 'kedarkantha'] as const;

/**
 * Ordered filename keyword matchers for legacy WordPress brochure PDFs under
 * `/wp-content/uploads/.../*.pdf`. More specific multi-word treks come first so
 * e.g. "kuari-pass-pangarchulla" or "kasol-kheerganga" match the exact trek page.
 */
const LEGACY_WP_PDF_RULES: ReadonlyArray<{ pattern: RegExp; target: string }> = [
  { pattern: /pangarchulla/, target: '/treks/kuari-pass-pangarchulla-trek' },
  { pattern: /(?:kuari|kauri).*rishikesh/, target: '/treks/kuari-pass-trek-from-rishikesh' },
  { pattern: /(?:kuari|kauri)/, target: '/treks/kuari-pass-trek' },
  { pattern: /(?:bunbuni|buni-buni).*kheerganga/, target: '/treks/buni-buni-kheerganga-trek' },
  { pattern: /(?:bunbuni|buni-buni).*delhi/, target: '/treks/bunbuni-pass-trek-from-delhi' },
  { pattern: /(?:bunbuni|buni-buni)/, target: '/treks/bunbuni-pass-trek' },
  { pattern: /kasol.*kheerganga|kheerganga.*kasol/, target: '/treks/kasol-with-kheerganga-trek' },
  { pattern: /kheerganga|khirganga/, target: '/treks/kheerganga-trek' },
  { pattern: /kedarkantha/, target: '/treks/kedarkantha' },
  { pattern: /brahmatal/, target: '/treks/brahmatal-trek' },
  { pattern: /dayara(?:-bugyal)?/, target: '/treks/dayara-bugyal-trek' },
  { pattern: /hampta/, target: '/treks/hampta-pass-trek' },
  { pattern: /sar-pass/, target: '/treks/sar-pass-trek' },
  { pattern: /beas-kund/, target: '/treks/beas-kund-trek' },
  { pattern: /bhrigu/, target: '/treks/bhrigu-lake-trek' },
  { pattern: /har-ki-dun|harkidun/, target: '/treks/har-ki-dun-trek' },
  { pattern: /valley-of-flowers|vof/, target: '/treks/valley-of-flowers-trek' },
  { pattern: /kashmir-great-lakes|kgl/, target: '/treks/kashmir-great-lakes-trek' },
  { pattern: /chopta|tungnath|chandrashila/, target: '/treks/chopta-tungnath-trek' },
  { pattern: /gaumukh|gomukh|tapovan/, target: '/treks/gaumukh-tapovan-trek' },
  { pattern: /pin-bhaba/, target: '/treks/pin-bhaba-pass-trek' },
  { pattern: /buran-ghati/, target: '/treks/buran-ghati-trek' },
  { pattern: /bali-pass/, target: '/treks/bali-pass-trek' },
  { pattern: /phulara/, target: '/treks/phulara-ridge-trek' },
  { pattern: /roopkund/, target: '/treks/roopkund-trek' },
  { pattern: /friendship-peak/, target: '/expeditions/friendship-peak' },
  { pattern: /black-peak|kalanag/, target: '/expeditions/black-peak' },
];

/**
 * Match any legacy `/wp-content/uploads/.../*.pdf` URL to its live trek page by
 * normalized filename keywords, falling back to `/treks` instead of 404.
 */
export function resolveLegacyWpPdfRedirect(normalizedLowerPath: string): string | null {
  if (!normalizedLowerPath.startsWith('/wp-content/uploads/') || !normalizedLowerPath.endsWith('.pdf')) {
    return null;
  }
  const filename = normalizedLowerPath.slice(normalizedLowerPath.lastIndexOf('/') + 1, -4);
  const stem = filename.replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
  if (stem) {
    for (const rule of LEGACY_WP_PDF_RULES) {
      if (rule.pattern.test(stem)) return rule.target;
    }
  }
  return '/treks';
}

const STATIC_ASSET = /\.(?:css|js|mjs|map|woff2?|ttf|eot|ico|png|jpe?g|gif|svg|webp|avif|xml|txt)$/i;

export function normalizeRedirectPath(pathname: string): string {
  let path = pathname || '/';
  try {
    path = decodeURIComponent(path);
  } catch {
    // Keep the raw path when it is not valid percent-encoding.
  }
  if (!path.startsWith('/')) path = `/${path}`;
  path = path.replace(/\/{2,}/g, '/');
  if (path.length > 1) path = path.replace(/\/+$/, '');
  return path || '/';
}

function withQuery(path: string, search: string): string {
  if (!search || search === '?') return path;
  return `${path}${search.startsWith('?') ? search : `?${search}`}`;
}

/**
 * Resolve a request path to a same-origin redirect target (path + query), or null.
 * Alias and legacy matches win over a plain trailing-slash strip so
 * `/treks/kuari-pass/` goes to `/treks/kuari-pass-trek` in one hop.
 */
export function resolveRedirect(pathname: string, search = ''): string | null {
  const raw = pathname || '/';
  if (raw.startsWith('/_') || raw.startsWith('/@')) return null;

  const normalized = normalizeRedirectPath(raw);
  const key = normalized.toLowerCase();

  if (STATIC_ASSET.test(key) && !key.startsWith('/wp-content/')) return null;

  let target: string | null = LEGACY_EXACT_REDIRECTS[key] ?? resolveLegacyWpPdfRedirect(key);

  if (!target && (key === '/tag' || key.startsWith('/tag/'))) target = '/blog';
  if (!target && (key === '/author' || key.startsWith('/author/'))) target = '/blog';

  const hadTrailingSlash = raw.length > 1 && raw.endsWith('/');
  if (!target && hadTrailingSlash) target = normalized;

  if (!target) return null;
  if (raw === target) return null;

  return withQuery(target, search);
}

/** `/product/<slug>` -> `/treks/<slug>` only when that trek is published. */
export function productTrekRedirect(slug: string, trekExists: boolean): string | null {
  const clean = slug.trim().toLowerCase().replace(/^\/+|\/+$/g, '');
  if (!trekExists || !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(clean)) return null;
  return `/treks/${clean}`;
}


