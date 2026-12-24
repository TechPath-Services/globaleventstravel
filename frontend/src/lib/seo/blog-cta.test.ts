import { describe, expect, it } from 'vitest';
import { buildBlogWhatsAppUrl, splitHtmlForInlineCta } from './blog-cta';

describe('blog CTA helpers', () => {
  it('builds a WhatsApp URL using the official number and post title', () => {
    const url = buildBlogWhatsAppUrl({
      postTitle: 'Kedarkantha Trek in January 2027',
      trekName: 'Kedarkantha Trek',
    });
    expect(url.startsWith('https://wa.me/916383313359?text=')).toBe(true);
    expect(url).not.toContain('96000');
    const text = decodeURIComponent(url.split('text=')[1]);
    expect(text).toContain('Kedarkantha Trek in January 2027');
    expect(text).toContain('Kedarkantha Trek');
  });

  it('falls back cleanly when no specific trek is matched', () => {
    const url = buildBlogWhatsAppUrl({ postTitle: 'Winter Layering Guide' });
    expect(url.startsWith('https://wa.me/916383313359?text=')).toBe(true);
    const text = decodeURIComponent(url.split('text=')[1]);
    expect(text).toContain('Winter Layering Guide');
  });

  it('splits rendered HTML before the 2nd h2 for short multi-section articles', () => {
    const html = '<h2>Intro</h2><p>A</p><h2>Itinerary</h2><p>B</p><h2>Packing</h2><p>C</p>';
    const split = splitHtmlForInlineCta(html);
    expect(split).not.toBeNull();
    expect(split?.before).toBe('<h2>Intro</h2><p>A</p>');
    expect(split?.after).toBe('<h2>Itinerary</h2><p>B</p><h2>Packing</h2><p>C</p>');
  });

  it('splits near the midpoint for longer articles with 4+ h2 headings', () => {
    const html = '<h2>1</h2><p>a</p><h2>2</h2><p>b</p><h2>3</h2><p>c</p><h2>4</h2><p>d</p>';
    const split = splitHtmlForInlineCta(html);
    expect(split?.before).toBe('<h2>1</h2><p>a</p><h2>2</h2><p>b</p>');
    expect(split?.after).toBe('<h2>3</h2><p>c</p><h2>4</h2><p>d</p>');
  });

  it('returns null when fewer than 2 h2 headings exist', () => {
    expect(splitHtmlForInlineCta('<h2>Only one</h2><p>Hello</p>')).toBeNull();
    expect(splitHtmlForInlineCta('<p>No headings</p>')).toBeNull();
  });
});
