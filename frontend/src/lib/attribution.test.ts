import { describe, expect, it } from 'vitest';

import { emptyStoredAttribution, mergeFirstTouch } from './attribution';

describe('mergeFirstTouch', () => {
  it('keeps the first campaign parameters and ignores later ones', () => {
    const first = mergeFirstTouch(
      null,
      new URLSearchParams('utm_source=google&gclid=abc&fbclid=fb&ref=campus-ambassador'),
      'https://www.google.com/search',
      'https://globaleventstravels.com',
    );
    expect(first.utm_source).toBe('google');
    expect(first.gclid).toBe('abc');
    expect(first.fbclid).toBe('fb');
    expect(first.ref).toBe('campus-ambassador');
    expect(first.referrer).toBe('https://www.google.com/search');

    const second = mergeFirstTouch(
      first,
      new URLSearchParams('utm_source=facebook&utm_medium=cpc&gclid=later&ref=other'),
      'https://globaleventstravels.com/treks',
      'https://globaleventstravels.com',
    );
    expect(second.utm_source).toBe('google');
    expect(second.utm_medium).toBe('cpc');
    expect(second.gclid).toBe('abc');
    expect(second.ref).toBe('campus-ambassador');
    expect(second.referrer).toBe('https://www.google.com/search');
  });

  it('ignores a same-site referrer and an invalid ref', () => {
    const stored = mergeFirstTouch(
      emptyStoredAttribution(),
      new URLSearchParams('ref=has space'),
      'https://globaleventstravels.com/blog',
      'https://globaleventstravels.com',
    );
    expect(stored.ref).toBeNull();
    expect(stored.referrer).toBeNull();
  });
});
