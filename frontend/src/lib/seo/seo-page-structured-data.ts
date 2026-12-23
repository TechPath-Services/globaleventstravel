import { breadcrumbJsonLd, faqJsonLd, graph } from '@/lib/marketing/server';
import type { SeoPagePublic } from '@/lib/types';

export function buildSeoPageJsonLd(page: SeoPagePublic, origin: string) {
  const base = origin.replace(/\/+$/, '');
  const canonical = page.canonical_url?.trim() || `${base}/${page.slug}`;
  const headline = page.h1?.trim() || page.title;
  const description = page.meta_description?.trim() || page.answer_summary?.trim() || page.subtitle?.trim() || '';

  const mainNode: Record<string, unknown> = {
    '@type': page.schema_type || 'CollectionPage',
    '@id': `${canonical}#webpage`,
    url: canonical,
    name: headline,
    headline,
    description,
    dateModified: page.updated_at,
  };
  if (page.published_at) mainNode.datePublished = page.published_at;
  if (page.hero_image) mainNode.image = page.hero_image;

  const breadcrumbs = breadcrumbJsonLd(origin, [
    { name: 'Home', path: '/' },
    { name: 'Treks', path: '/treks' },
    { name: page.title, path: `/${page.slug}` },
  ]);

  const itemList =
    page.resolved_treks && page.resolved_treks.length > 0
      ? {
          '@type': 'ItemList',
          name: headline,
          numberOfItems: page.resolved_treks.length,
          itemListElement: page.resolved_treks.map((t, index) => ({
            '@type': 'ListItem',
            position: index + 1,
            url: `${base}/treks/${t.slug}`,
            item: {
              '@type': 'TouristTrip',
              name: t.name,
              url: `${base}/treks/${t.slug}`,
              description: t.short_description || `${t.duration} days ${t.difficulty} trek in ${t.location}`,
              ...(t.featured_image ? { image: t.featured_image } : {}),
              offers: {
                '@type': 'Offer',
                price: t.next_batch?.price_override ?? t.price,
                priceCurrency: 'INR',
                availability: 'https://schema.org/InStock',
                url: `${base}/treks/${t.slug}`,
              },
            },
          })),
        }
      : null;

  const faqs =
    page.faqs && page.faqs.length > 0
      ? faqJsonLd(page.faqs.filter((f) => f.question?.trim() && f.answer?.trim()))
      : null;

  const howTo =
    page.howto && page.howto.length > 0
      ? {
          '@type': 'HowTo',
          name: `How to plan ${headline}`,
          step: page.howto
            .filter((s) => s.step?.trim() && s.text?.trim())
            .map((s, idx) => ({
              '@type': 'HowToStep',
              position: idx + 1,
              name: s.step.trim(),
              text: s.text.trim(),
            })),
        }
      : null;

  return graph(mainNode, breadcrumbs, itemList, faqs, howTo);
}
