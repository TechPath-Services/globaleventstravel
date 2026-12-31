import { includesTerm, trekPhrase, type TrekRef } from './mentions';
import { canonicalBlogSlug, isRedirectedBlogSlug } from './redirects';

export interface HubTrek extends TrekRef {
  id?: number;
  short_description?: string | null;
  description?: string | null;
  duration?: number | null;
  max_altitude?: number | null;
  distance?: number | null;
  location?: string | null;
  difficulty?: string | null;
  best_season?: string[] | null;
  featured_image?: string | null;
  status?: string | null;
  updated_at?: string | null;
  created_at?: string | null;
}

export interface HubBlogPost {
  id?: number;
  slug: string;
  title: string;
  excerpt?: string | null;
  featuredImage?: string | null;
  featured_image?: string | null;
  publishDate?: string | null;
  publish_date?: string | null;
  publishedAt?: string | null;
  published_at?: string | null;
  createdAt?: string | null;
  created_at?: string | null;
  updatedAt?: string | null;
  updated_at?: string | null;
  readTime?: number | null;
  read_time?: number | null;
  category?: string | null;
  categoryName?: string | null;
  categorySlug?: string | null;
  tags?: string[] | null;
  status?: string | null;
}

export type HubTopicId =
  | 'seasons'
  | 'routes'
  | 'budget'
  | 'prep'
  | 'safety'
  | 'comparisons'
  | 'general';

export interface HubTopicGroup<T extends HubBlogPost = HubBlogPost> {
  id: HubTopicId;
  label: string;
  description: string;
  posts: T[];
}

const TOPIC_META: Record<HubTopicId, { label: string; description: string }> = {
  seasons: {
    label: 'Seasons, Snow & Month Guides',
    description: 'Best time to go, month-by-month snow and weather, and long-weekend batch planning.',
  },
  routes: {
    label: 'Routes, Itineraries & How to Reach',
    description: 'City-to-base-camp transport, day-by-day trails, campsites, and summit logistics.',
  },
  budget: {
    label: 'Cost, Budget & Packages',
    description: 'All-in cost breakdowns, rental estimates, student savings, and package details.',
  },
  prep: {
    label: 'Packing, Fitness & Trekker Guides',
    description: 'Gear checklists, fitness plans, and tips for beginners, solo trekkers, and families.',
  },
  safety: {
    label: 'Safety, Permits & Trail Conditions',
    description: 'Forest permits, altitude safety, mobile network, food, stays, and trail updates.',
  },
  comparisons: {
    label: 'Comparisons & Nearby Extensions',
    description: 'Side-by-side trek comparisons and nearby valley villages to combine with your trip.',
  },
  general: {
    label: 'Complete Guides & Stories',
    description: 'Overview guides, FAQs, and real stories from the trail.',
  },
};

const TOPIC_ORDER: HubTopicId[] = [
  'seasons',
  'routes',
  'budget',
  'prep',
  'safety',
  'comparisons',
  'general',
];

const EXTRA_TREK_ALIASES: Record<string, string[]> = {
  'kheerganga-trek': ['kheerganga', 'kasol', 'parvati valley'],
  'kasol-with-kheerganga-trek': ['kheerganga', 'kasol', 'parvati valley'],
  'buni-buni-kheerganga-trek': ['bunbuni', 'buni buni', 'kheerganga'],
  'bunbuni-pass-trek': ['bunbuni', 'buni buni'],
  'bunbuni-pass-trek-from-delhi': ['bunbuni', 'buni buni'],
  'kuari-pass-trek': ['kuari pass', 'kauri pass'],
  'kuari-pass-trek-from-rishikesh': ['kuari pass', 'kauri pass'],
  'kuari-pass-pangarchulla-trek': ['kuari pass', 'pangarchulla'],
  'sar-pass-trek': ['sar pass'],
  'hampta-pass-trek': ['hampta pass', 'hampta'],
  'gulabi-kantha-trek': ['gulabi kantha'],
  'har-ki-dun-trek': ['har ki dun'],
  kedarkantha: ['kedarkantha'],
};

export function trekHubAliases(trek: TrekRef): string[] {
  const aliases = new Set<string>();
  const slugKey = (trek.slug || '').trim().toLowerCase();
  const { phrase, tokens } = trekPhrase(trek);

  if (phrase.length >= 4) aliases.add(phrase);
  for (const token of tokens) {
    if (token.length >= 6) aliases.add(token);
  }
  for (const extra of EXTRA_TREK_ALIASES[slugKey] ?? []) {
    aliases.add(extra.toLowerCase());
  }
  return [...aliases];
}

function postTagAndCategoryText(post: HubBlogPost): string {
  const parts: string[] = [];
  if (Array.isArray(post.tags)) {
    for (const tag of post.tags) {
      if (tag) parts.push(tag.replace(/[-_]+/g, ' '));
    }
  }
  if (post.categoryName) parts.push(post.categoryName);
  if (post.category) parts.push(post.category.replace(/[-_]+/g, ' '));
  if (post.categorySlug) parts.push(post.categorySlug.replace(/[-_]+/g, ' '));
  return parts.join(' ').toLowerCase();
}

function postTitleSlugText(post: HubBlogPost): string {
  return [post.title, post.slug?.replace(/-/g, ' '), post.excerpt]
    .filter((value): value is string => Boolean(value))
    .join(' ')
    .replace(/<[^>]+>/g, ' ')
    .toLowerCase();
}

export function isPublishedBlogPost(post: HubBlogPost): boolean {
  const status = (post.status || '').trim().toLowerCase();
  return !status || status === 'published';
}

export function postMatchesTrek(post: HubBlogPost, trek: TrekRef): boolean {
  const slug = (post.slug || '').trim();
  const title = (post.title || '').trim();
  if (!slug || !title) return false;
  if (!isPublishedBlogPost(post)) return false;
  if (isRedirectedBlogSlug(slug)) return false;

  const aliases = trekHubAliases(trek);
  if (aliases.length === 0) return false;

  const taxText = postTagAndCategoryText(post);
  if (taxText && aliases.some((alias) => includesTerm(taxText, alias))) {
    return true;
  }

  const bodyText = postTitleSlugText(post);
  return aliases.some((alias) => includesTerm(bodyText, alias));
}

export function postSortTimestamp(post: HubBlogPost): number {
  const raw =
    post.publishDate ||
    post.publish_date ||
    post.publishedAt ||
    post.published_at ||
    post.updatedAt ||
    post.updated_at ||
    post.createdAt ||
    post.created_at;
  if (!raw) return 0;
  const ts = Date.parse(raw);
  return Number.isNaN(ts) ? 0 : ts;
}

export function selectTrekHubPosts<T extends HubBlogPost>(posts: T[], trek: TrekRef): T[] {
  const publishedSlugs = new Set(
    posts
      .filter((post) => isPublishedBlogPost(post))
      .map((post) => (post.slug || '').trim())
      .filter(Boolean),
  );

  const seen = new Set<string>();
  const matched: T[] = [];

  for (const post of posts) {
    const slug = (post.slug || '').trim();
    if (!slug || seen.has(slug)) continue;
    if (!postMatchesTrek(post, trek)) continue;
    if (canonicalBlogSlug(slug, publishedSlugs).toLowerCase() !== slug.toLowerCase()) continue;
    seen.add(slug);
    matched.push(post);
  }

  return matched.sort((a, b) => {
    const timeDiff = postSortTimestamp(b) - postSortTimestamp(a);
    if (timeDiff !== 0) return timeDiff;
    return a.title.localeCompare(b.title);
  });
}

const TOPIC_RULES: { id: HubTopicId; re: RegExp }[] = [
  {
    id: 'comparisons',
    re: /\b(vs|versus|compare|comparison|compared|alternative|alternatives|nearby|tosh|malana|rasol|manikaran|grahan|chandratal|extension|extensions)\b/i,
  },
  {
    id: 'seasons',
    re: /\b(january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec|winter|summer|monsoon|autumn|spring|snow|snowfall|weather|temperature|best time|season|long weekend|long weekends|holiday|holi|republic day|independence day|diwali|christmas|new year|bakrid|muharram|calendar|batches|dates)\b/i,
  },
  {
    id: 'routes',
    re: /\b(how to reach|from delhi|from mumbai|from bangalore|from bengaluru|from pune|from chandigarh|from kolkata|from hyderabad|from ahmedabad|from dehradun|from jaipur|from lucknow|from chennai|from rishikesh|from bhuntar|volvo|bus|train|flight|route|itinerary|campsite|camp|summit day|base camp|trail|distance|map|barshaini|sankri|day by day|juda ka talab|seema thach|madesh|snow slide)\b/i,
  },
  {
    id: 'budget',
    re: /\b(cost|budget|price|package|packages|rental|rent|cheap|student|save money|breakdown|expense|expenses|fee|fees|deals|booking|worth it)\b/i,
  },
  {
    id: 'prep',
    re: /\b(packing|pack|gear|shoes|jacket|clothes|clothing|fitness|training|prepare|preparation|beginner|beginners|first time|solo|female|women|family|kids|children|couple|couples|group|college|age|checklist|what to carry|photography|astrophotography)\b/i,
  },
  {
    id: 'safety',
    re: /\b(safety|safe|permit|permits|network|mobile|atm|cash|hospital|medical|ams|altitude|sickness|rules|myths|faq|faqs|closed|open|reopen|alert|trail report|conditions|water|food|cafe|cafes|homestay|stay|hot spring|hot springs|toilet|washroom|hygiene)\b/i,
  },
];

export function classifyBlogTopic(post: HubBlogPost): HubTopicId {
  const taxText = postTagAndCategoryText(post);
  if (taxText) {
    for (const rule of TOPIC_RULES) {
      if (rule.re.test(taxText)) return rule.id;
    }
  }
  const titleSlug = [post.title, post.slug?.replace(/-/g, ' ')].filter(Boolean).join(' ');
  for (const rule of TOPIC_RULES) {
    if (rule.re.test(titleSlug)) return rule.id;
  }
  return 'general';
}

export function groupHubPostsByTopic<T extends HubBlogPost>(posts: T[]): HubTopicGroup<T>[] {
  const buckets = new Map<HubTopicId, T[]>();
  for (const post of posts) {
    const topic = classifyBlogTopic(post);
    const list = buckets.get(topic) ?? [];
    list.push(post);
    buckets.set(topic, list);
  }

  const groups: HubTopicGroup<T>[] = [];
  for (const id of TOPIC_ORDER) {
    const list = buckets.get(id);
    if (!list || list.length === 0) continue;
    groups.push({
      id,
      label: TOPIC_META[id].label,
      description: TOPIC_META[id].description,
      posts: list,
    });
  }
  return groups;
}

export function trekHubTitle(trek: HubTrek, year = new Date().getFullYear()): string {
  const cleanName = (trek.name || '').trim();
  const full = `Complete ${cleanName} Guides (${year}) — Routes, Snow, Cost & Tips`;
  return full.length <= 68 ? full : `Complete ${cleanName} Guides (${year})`;
}

export function trekHubMetaDescription(trek: HubTrek, postCount: number): string {
  const cleanName = (trek.name || '').trim();
  const facts: string[] = [];
  if (typeof trek.duration === 'number' && trek.duration > 0) {
    facts.push(`${trek.duration}-day itinerary`);
  }
  if (typeof trek.max_altitude === 'number' && trek.max_altitude > 0) {
    facts.push(`${trek.max_altitude.toLocaleString('en-IN')} m summit`);
  }
  if (typeof trek.price === 'number' && trek.price > 0) {
    facts.push(`from ₹${Math.round(trek.price).toLocaleString('en-IN')}`);
  }
  const factLine = facts.length > 0 ? ` (${facts.join(', ')})` : '';
  const countLine =
    postCount > 0
      ? `Browse ${postCount} published ${cleanName} guides`
      : `Explore our complete ${cleanName} planning hub`;
  const desc = `${countLine}${factLine}: best season, snow updates, how to reach, budget breakdown, packing lists, and booking details with Global Events Travels.`;
  return desc.length <= 160 ? desc : `${desc.slice(0, 157).trimEnd()}...`;
}

export function trekHubStructuredData(
  trek: HubTrek,
  posts: HubBlogPost[],
  options: { origin: string; publisherName: string; year?: number },
): Record<string, unknown> {
  const base = options.origin.replace(/\/$/, '');
  const hubUrl = `${base}/guides/${encodeURIComponent(trek.slug)}`;
  const trekUrl = `${base}/treks/${encodeURIComponent(trek.slug)}`;

  const breadcrumb = {
    '@type': 'BreadcrumbList',
    '@id': `${hubUrl}#breadcrumb`,
    itemListElement: [
      { '@type': 'ListItem', position: 1, name: 'Home', item: `${base}/` },
      { '@type': 'ListItem', position: 2, name: 'Trek Guides', item: `${base}/guides` },
      { '@type': 'ListItem', position: 3, name: `${trek.name} Guides`, item: hubUrl },
    ],
  };

  const itemList = {
    '@type': 'ItemList',
    '@id': `${hubUrl}#articles`,
    name: `${trek.name} Articles & Guides`,
    numberOfItems: posts.length,
    itemListElement: posts.map((post, index) => ({
      '@type': 'ListItem',
      position: index + 1,
      name: post.title,
      url: `${base}/blog/${encodeURIComponent(post.slug)}`,
    })),
  };

  const collectionPage: Record<string, unknown> = {
    '@type': 'CollectionPage',
    '@id': `${hubUrl}#collection`,
    url: hubUrl,
    name: trekHubTitle(trek, options.year),
    description: trekHubMetaDescription(trek, posts.length),
    isPartOf: { '@id': `${base}/#website` },
    about: {
      '@type': 'TouristTrip',
      name: trek.name,
      url: trekUrl,
    },
    publisher: {
      '@type': 'Organization',
      name: options.publisherName,
      url: `${base}/`,
    },
    mainEntity: itemList,
  };

  return {
    '@context': 'https://schema.org',
    '@graph': [breadcrumb, collectionPage],
  };
}
