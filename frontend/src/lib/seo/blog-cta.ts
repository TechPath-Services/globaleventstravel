import { WHATSAPP } from '@/lib/constants';

export interface BlogWhatsAppOptions {
  postTitle: string;
  trekName?: string | null;
}

/**
 * Build a WhatsApp consultation URL using the official Global Events Travels number,
 * prefilled with the current blog post title (and matched trek name when available).
 */
export function buildBlogWhatsAppUrl({ postTitle, trekName }: BlogWhatsAppOptions): string {
  const cleanTitle = postTitle.trim();
  const cleanTrek = trekName?.trim();
  const message = cleanTrek
    ? `Hi, I just read "${cleanTitle}" on your blog and want dates, cost & itinerary for ${cleanTrek}.`
    : `Hi, I just read "${cleanTitle}" on your blog and would like Himalayan trek dates & itinerary options.`;
  return `https://wa.me/${WHATSAPP.number}?text=${encodeURIComponent(message)}`;
}

/**
 * Split rendered blog article HTML cleanly before a mid-article <h2> heading so an
 * inline trek booking / WhatsApp consultation card can be placed inside the article
 * without breaking any tags. Returns null when fewer than 2 <h2> headings exist.
 */
export function splitHtmlForInlineCta(html: string): { before: string; after: string } | null {
  if (!html) return null;
  const matches = [...html.matchAll(/<h2\b[^>]*>/gi)];
  if (matches.length < 2) return null;
  const targetIndex = matches.length >= 4 ? Math.floor(matches.length / 2) : 1;
  const splitPos = matches[targetIndex].index;
  if (splitPos === undefined || splitPos <= 0) return null;
  return {
    before: html.slice(0, splitPos),
    after: html.slice(splitPos),
  };
}
