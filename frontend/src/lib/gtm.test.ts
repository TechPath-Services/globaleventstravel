import { describe, expect, it } from 'vitest';
import { DEFAULT_GTM_ID, gtmHeadScript, gtmNoscriptIframe, resolveGtmId } from './gtm';

describe('resolveGtmId', () => {
  it('uses the default container when the env value is unset', () => {
    expect(resolveGtmId(undefined)).toBe(DEFAULT_GTM_ID);
  });

  it('skips the snippet when the env value is an empty string', () => {
    expect(resolveGtmId('')).toBe('');
    expect(resolveGtmId('   ')).toBe('');
  });

  it('accepts an explicit container id', () => {
    expect(resolveGtmId('GTM-ABC123')).toBe('GTM-ABC123');
  });

  it('skips values that are not container ids', () => {
    expect(resolveGtmId('not-a-container')).toBe('');
    expect(resolveGtmId("GTM-X');alert(1)//")).toBe('');
  });
});

describe('gtm snippets', () => {
  it('embeds the container id once in the official loader and noscript iframe', () => {
    const id = 'GTM-5TXZGRPD';
    const script = gtmHeadScript(id);
    const noscript = gtmNoscriptIframe(id);

    expect(script).toContain(`'${id}'`);
    expect(script).toContain('https://www.googletagmanager.com/gtm.js?id=');
    expect(script).toContain("(window,document,'script','dataLayer'");
    expect(script.match(/GTM-5TXZGRPD/g)).toHaveLength(1);

    expect(noscript).toBe(
      `<noscript><iframe src="https://www.googletagmanager.com/ns.html?id=${id}" height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>`,
    );
    expect(noscript.match(/GTM-5TXZGRPD/g)).toHaveLength(1);
  });
});
