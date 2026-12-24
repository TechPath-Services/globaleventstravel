import { afterEach, describe, expect, it, vi } from 'vitest';
import { track, trackWhatsAppLeadClick } from './analytics';

describe('marketing analytics track()', () => {
  const originalWindow = globalThis.window;

  afterEach(() => {
    if (originalWindow === undefined) {
      delete (globalThis as { window?: unknown }).window;
    } else {
      (globalThis as { window?: unknown }).window = originalWindow;
    }
  });

  it('pushes to window.dataLayer for GTM when window.gtag is absent', () => {
    const dataLayer: unknown[] = [];
    (globalThis as { window?: unknown }).window = { dataLayer };

    track('calculator_interact', { trek: 'kedarkantha', people: 2 });
    expect(dataLayer).toEqual([
      { event: 'calculator_interact', trek: 'kedarkantha', people: 2 },
    ]);
  });

  it('initializes window.dataLayer if missing and fires whatsapp_lead_click', () => {
    const win: { dataLayer?: unknown[] } = {};
    (globalThis as { window?: unknown }).window = win;

    trackWhatsAppLeadClick({ source: 'blog_sticky_mobile_cta', blog_slug: 'kuari-pass' });
    expect(win.dataLayer).toEqual([
      {
        event: 'whatsapp_lead_click',
        source: 'blog_sticky_mobile_cta',
        blog_slug: 'kuari-pass',
      },
    ]);
  });

  it('uses window.gtag when present without double-pushing to dataLayer', () => {
    const gtag = vi.fn();
    const dataLayer: unknown[] = [];
    (globalThis as { window?: unknown }).window = { gtag, dataLayer };

    track('calculator_view', { trek: 'brahmatal' });
    expect(gtag).toHaveBeenCalledWith('event', 'calculator_view', { trek: 'brahmatal' });
    expect(dataLayer).toEqual([]);
  });
});
