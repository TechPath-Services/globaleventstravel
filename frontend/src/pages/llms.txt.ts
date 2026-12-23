import type { APIRoute } from 'astro';
import { citiesApi, seoPagesApi, treksApi } from '@/lib/api';
import { SITE_CONFIG } from '@/lib/constants';

export const prerender = false;

export const GET: APIRoute = async ({ site }) => {
  const origin = (site ?? new URL(SITE_CONFIG.url)).origin.replace(/\/+$/, '');

  const [treksRes, citiesRes, seoPagesRes] = await Promise.all([
    treksApi.getAll({ status: 'published', limit: 100 }).catch(() => ({ items: [] })),
    citiesApi.list().catch(() => []),
    seoPagesApi.list({ limit: 200 }).catch(() => ({ items: [] })),
  ]);

  const treks = treksRes.items ?? [];
  const cities = Array.isArray(citiesRes) ? citiesRes : [];
  const seoPages = (seoPagesRes.items ?? []).filter((p) => !p.noindex);

  const lines: string[] = [
    `# ${SITE_CONFIG.name}`,
    '',
    `> ${SITE_CONFIG.name} offers guided Himalayan treks and mountaineering expeditions in Uttarakhand, Himachal Pradesh, and Kashmir with verified Forest Department permits and certified trek leaders.`,
    `> Website: ${origin} | Phone / WhatsApp: ${SITE_CONFIG.phone} | Email: ${SITE_CONFIG.email}`,
    '',
  ];

  if (seoPages.length > 0) {
    lines.push('## Curated Trek Guides & Collections');
    for (const p of seoPages) {
      const summary = p.answer_summary?.replace(/\s+/g, ' ').trim();
      lines.push(`- [${p.title}](${origin}/${p.slug})${summary ? `: ${summary}` : ''}`);
    }
    lines.push('');
  }

  if (treks.length > 0) {
    lines.push('## Himalayan Treks');
    for (const t of treks) {
      const desc = t.short_description?.replace(/\s+/g, ' ').trim();
      const meta = `${t.duration} days, ${t.difficulty}, ₹${Math.round(t.price)} + 5% GST, ${t.location}`;
      lines.push(`- [${t.name}](${origin}/treks/${t.slug}): ${meta}${desc ? ` — ${desc}` : ''}`);
    }
    lines.push('');
  }

  if (cities.length > 0) {
    lines.push('## Treks by Departure City');
    for (const c of cities) {
      lines.push(`- [Treks from ${c.name}](${origin}/treks-from/${c.slug})`);
    }
    lines.push('');
  }

  lines.push('## Key Pages');
  lines.push(`- [All Treks](${origin}/treks)`);
  lines.push(`- [Expeditions](${origin}/expeditions)`);
  lines.push(`- [Blog](${origin}/blog)`);
  lines.push(`- [Student Discount](${origin}/student-discount)`);
  lines.push(`- [Contact](${origin}/contact)`);
  lines.push('');

  return new Response(lines.join('\n'), {
    status: 200,
    headers: {
      'Content-Type': 'text/plain; charset=utf-8',
      'Cache-Control': 'public, max-age=3600',
    },
  });
};
