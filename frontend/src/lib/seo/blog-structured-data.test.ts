import { describe, expect, it } from 'vitest';

import { renderBlogContent } from '@/lib/blog-markdown';

import { blogArticleTimes, blogStructuredData } from './blog-structured-data';
import { imageSizeFromBuffer } from './image-size';
import { trekStructuredData } from './trek-structured-data';

const ORIGIN = 'https://globaleventstravels.com';
const CANONICAL = `${ORIGIN}/blog/kuari-pass-trek-in-december-2026-snow-cold-water`;
const IMAGE =
  'https://techpath.blob.core.windows.net/blog-images/kuari-december.webp';

const decemberPost = {
  title: 'Kuari Pass Trek in December 2026: Snow, Cold & Water',
  slug: 'kuari-pass-trek-in-december-2026-snow-cold-water',
  excerpt: 'Snow, cold, and drinking water on the December Kuari Pass trek.',
  publishDate: '2026-12-03',
  publishedAt: '2026-12-03T05:33:09',
  updatedAt: '2026-12-03T14:17:09',
  featuredImage: IMAGE,
};

const faqMarkdown = `
## FAQs

### Q1. Can I expect snow on the Kuari Pass trek in December 2026?

Yes. Early December brings frost and patchy snow above 3,000 m.

### Q2. What is the minimum temperature at Khullara campsite in December?

Khullara drops to **−6 °C to −12 °C** on December nights.

## Get the Kuari Pass December 2026 Itinerary PDF

Call us.
`;

describe('blog structured data', () => {
  const rendered = renderBlogContent(faqMarkdown, 'markdown');

  it('reads the visible FAQ wording, including an FAQs heading', () => {
    expect(rendered.faqs).toEqual([
      {
        question: 'Q1. Can I expect snow on the Kuari Pass trek in December 2026?',
        answer: 'Yes. Early December brings frost and patchy snow above 3,000 m.',
      },
      {
        question: 'Q2. What is the minimum temperature at Khullara campsite in December?',
        answer: 'Khullara drops to −6 °C to −12 °C on December nights.',
      },
    ]);
    expect(rendered.html).toContain('Q1. Can I expect snow');
    expect(rendered.html).not.toContain('**');
  });

  it('leaves FAQPage off a post with no visible FAQs', () => {
    const plain = renderBlogContent('## Quick Answer\n\nThe trek is open.\n', 'markdown');
    expect(plain.faqs).toEqual([]);
    const data = blogStructuredData(decemberPost, {
      origin: ORIGIN,
      publisherName: 'Global Events Travels',
      canonicalUrl: CANONICAL,
      imageUrl: IMAGE,
      imageWidth: 1280,
      imageHeight: 500,
      faqs: plain.faqs,
    });
    expect(data['@graph'].map((node) => node['@type'])).toEqual(['Article', 'BreadcrumbList']);
  });

  it('builds Article, breadcrumbs, and FAQPage for the December post', () => {
    const times = blogArticleTimes(decemberPost);
    expect(times).toEqual({
      datePublished: '2026-12-03',
      dateModified: '2026-12-03T14:17:09.000Z',
      publishedTime: '2026-12-03T05:33:09.000Z',
      modifiedTime: '2026-12-03T14:17:09.000Z',
    });

    const data = blogStructuredData(decemberPost, {
      origin: ORIGIN,
      publisherName: 'Global Events Travels',
      canonicalUrl: CANONICAL,
      imageUrl: IMAGE,
      imageWidth: 1280,
      imageHeight: 500,
      faqs: rendered.faqs,
    });

    expect(data['@context']).toBe('https://schema.org');
    const graph = data['@graph'];
    const article = graph.find((node) => node['@type'] === 'Article');
    expect(article).toMatchObject({
      '@type': 'Article',
      headline: decemberPost.title,
      datePublished: '2026-12-03',
      dateModified: '2026-12-03T14:17:09.000Z',
      mainEntityOfPage: CANONICAL,
      author: { '@type': 'Organization', name: 'Global Events Travels', url: ORIGIN },
      publisher: {
        '@type': 'Organization',
        name: 'Global Events Travels',
        url: ORIGIN,
        logo: { '@type': 'ImageObject', url: `${ORIGIN}/logo.webp` },
      },
      image: { '@type': 'ImageObject', url: IMAGE, width: 1280, height: 500 },
    });

    const crumbs = graph.find((node) => node['@type'] === 'BreadcrumbList') as {
      itemListElement: { name: string; item: string }[];
    };
    expect(crumbs.itemListElement).toEqual([
      { '@type': 'ListItem', position: 1, name: 'Home', item: `${ORIGIN}/` },
      { '@type': 'ListItem', position: 2, name: 'Blog', item: `${ORIGIN}/blog` },
      { '@type': 'ListItem', position: 3, name: decemberPost.title, item: CANONICAL },
    ]);

    const faq = graph.find((node) => node['@type'] === 'FAQPage') as {
      mainEntity: { name: string; acceptedAnswer: { text: string } }[];
    };
    expect(faq.mainEntity.map((item) => item.name)).toEqual(rendered.faqs.map((item) => item.question));
    expect(faq.mainEntity[1].acceptedAnswer.text).toBe(rendered.faqs[1].answer);
    expect(JSON.stringify(data)).not.toContain('TouristTrip');
    expect(JSON.stringify(data)).not.toContain('Product');
  });

  it('does not change trek TouristTrip schema', () => {
    const data = trekStructuredData(
      {
        name: 'Kuari Pass Trek',
        slug: 'kuari-pass-trek',
        duration: 5,
        price: 6999,
        featured_image: IMAGE,
        faqs: [{ question: 'Is it open?', answer: 'Yes.' }],
      },
      { origin: ORIGIN, providerName: 'Global Events Travels', price: 6999 },
    );
    const types = data['@graph'].map((node) => node['@type']);
    expect(types).toEqual(['TouristTrip', 'BreadcrumbList', 'FAQPage']);
    expect(types).not.toContain('Article');
  });
});

describe('image size headers', () => {
  it('reads PNG, JPEG, and the Kuari WebP dimensions', () => {
    const png = new Uint8Array(24);
    png.set([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a], 0);
    png[16] = 0;
    png[17] = 0;
    png[18] = 0x05;
    png[19] = 0x00;
    png[20] = 0;
    png[21] = 0;
    png[22] = 0x01;
    png[23] = 0xf4;
    expect(imageSizeFromBuffer(png)).toEqual({ width: 1280, height: 500 });

    const jpeg = new Uint8Array([
      0xff, 0xd8, 0xff, 0xe0, 0x00, 0x0e, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0xff, 0xc0, 0x00,
      0x11, 0x08, 0x01, 0xf4, 0x05, 0x00, 0,
    ]);
    expect(imageSizeFromBuffer(jpeg)).toEqual({ width: 1280, height: 500 });

    // VP8 lossy header laid out the same way as the December feature image.
    const webp = new Uint8Array(32);
    webp.set([0x52, 0x49, 0x46, 0x46, 0, 0, 0, 0, 0x57, 0x45, 0x42, 0x50, 0x56, 0x50, 0x38, 0x20], 0);
    webp[26] = 1280 & 0xff;
    webp[27] = (1280 >> 8) & 0x3f;
    webp[28] = 500 & 0xff;
    webp[29] = (500 >> 8) & 0x3f;
    expect(imageSizeFromBuffer(webp)).toEqual({ width: 1280, height: 500 });
  });
});
