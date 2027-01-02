import { describe, expect, it } from 'vitest';

import {
  classifyBlogTopic,
  groupHubPostsByTopic,
  postMatchesTrek,
  selectTrekHubPosts,
  trekHubMetaDescription,
  trekHubStructuredData,
  trekHubTitle,
  type HubBlogPost,
  type HubTrek,
} from './trek-hubs';

const KEDARKANTHA: HubTrek = {
  slug: 'kedarkantha',
  name: 'Kedarkantha Trek',
  duration: 5,
  max_altitude: 3810,
  price: 5499,
  status: 'published',
};

const KHEERGANGA: HubTrek = {
  slug: 'kheerganga-trek',
  name: 'Kheerganga Trek',
  duration: 2,
  max_altitude: 2960,
  price: 1500,
  status: 'published',
};

const GULABI: HubTrek = {
  slug: 'gulabi-kantha-trek',
  name: 'Gulabi Kantha Trek',
  duration: 5,
  max_altitude: 4020,
  price: 8000,
  status: 'published',
};

describe('trek-hubs', () => {
  it('matches published posts by tag/category or title/slug and excludes drafts and redirected slugs', () => {
    const posts: HubBlogPost[] = [
      {
        slug: 'kedarkantha-trek-in-january-2027-snow-guide',
        title: 'Kedarkantha Trek in January 2027: Snow & Weather',
        status: 'published',
        publishDate: '2026-12-30',
      },
      {
        slug: 'kedarkantha-draft-post',
        title: 'Kedarkantha Draft Post',
        status: 'draft',
        publishDate: '2026-12-31',
      },
      {
        slug: 'unbelievable-kedarkantha-trek-deals-you-cant-resist',
        title: 'Unbelievable Kedarkantha Trek Deals',
        status: 'published',
        publishDate: '2026-01-01',
      },
      {
        slug: 'sankri-winter-packing-guide',
        title: 'Sankri Winter Packing Checklist',
        tags: ['kedarkantha', 'winter-gear'],
        status: 'published',
        publishDate: '2026-12-28',
      },
      {
        slug: 'hampta-pass-trek-guide-2026',
        title: 'Hampta Pass Trek Guide 2026',
        status: 'published',
        publishDate: '2026-12-20',
      },
    ];

    const matched = selectTrekHubPosts(posts, KEDARKANTHA);
    expect(matched.map((p) => p.slug)).toEqual([
      'kedarkantha-trek-in-january-2027-snow-guide',
      'sankri-winter-packing-guide',
    ]);
  });

  it('matches both Kheerganga and Kasol/Parvati Valley blogs to the Kheerganga hub', () => {
    const kasolPost: HubBlogPost = {
      slug: 'delhi-to-kasol-volvo-bus-guide-2027',
      title: 'Delhi to Kasol Volvo Bus Guide 2027',
      status: 'published',
    };
    const kheerPost: HubBlogPost = {
      slug: 'kheerganga-trek-hot-spring-rules',
      title: 'Kheerganga Trek Hot Spring Rules & Etiquette',
      status: 'published',
    };
    expect(postMatchesTrek(kasolPost, KHEERGANGA)).toBe(true);
    expect(postMatchesTrek(kheerPost, KHEERGANGA)).toBe(true);
    expect(postMatchesTrek(kasolPost, GULABI)).toBe(false);
  });

  it('groups posts into sensible topic clusters and omits empty groups', () => {
    const posts: HubBlogPost[] = [
      { slug: 'kedarkantha-in-january-2027', title: 'Kedarkantha Trek in January 2027 Snow Guide' },
      { slug: 'how-to-reach-kedarkantha-from-delhi', title: 'How to Reach Kedarkantha from Delhi' },
      { slug: 'kedarkantha-budget-cost-breakdown', title: 'Kedarkantha Trek Cost & Budget Breakdown' },
      { slug: 'kedarkantha-vs-gulabi-kantha-2027', title: 'Kedarkantha vs Gulabi Kantha Trek (2027)' },
      { slug: 'kedarkantha-packing-checklist', title: 'Kedarkantha Trek Packing Checklist for Beginners' },
      { slug: 'kedarkantha-permits-and-safety', title: 'Kedarkantha Forest Permits & Safety Guide' },
    ];

    expect(classifyBlogTopic(posts[0])).toBe('seasons');
    expect(classifyBlogTopic(posts[1])).toBe('routes');
    expect(classifyBlogTopic(posts[2])).toBe('budget');
    expect(classifyBlogTopic(posts[3])).toBe('comparisons');
    expect(classifyBlogTopic(posts[4])).toBe('prep');
    expect(classifyBlogTopic(posts[5])).toBe('safety');

    const groups = groupHubPostsByTopic(posts);
    expect(groups.map((g) => g.id)).toEqual([
      'seasons',
      'routes',
      'budget',
      'prep',
      'safety',
      'comparisons',
    ]);
  });

  it('emits BreadcrumbList and CollectionPage/ItemList JSON-LD with valid title & meta', () => {
    const posts: HubBlogPost[] = [
      { slug: 'kedarkantha-in-january-2027', title: 'Kedarkantha Trek in January 2027' },
    ];
    const title = trekHubTitle(KEDARKANTHA, 2027);
    const desc = trekHubMetaDescription(KEDARKANTHA, posts.length);
    expect(title).toContain('Kedarkantha Trek');
    expect(desc.length).toBeLessThanOrEqual(160);
    expect(desc).toContain('₹5,499');

    const ld = trekHubStructuredData(KEDARKANTHA, posts, {
      origin: 'https://globaleventstravels.com',
      publisherName: 'Global Events Travels',
      year: 2027,
    }) as { '@graph': Record<string, unknown>[] };

    expect(ld['@graph']).toHaveLength(2);
    expect(ld['@graph'][0]['@type']).toBe('BreadcrumbList');
    expect(ld['@graph'][1]['@type']).toBe('CollectionPage');
    const mainEntity = ld['@graph'][1].mainEntity as { '@type': string; numberOfItems: number };
    expect(mainEntity['@type']).toBe('ItemList');
    expect(mainEntity.numberOfItems).toBe(1);
  });
});
