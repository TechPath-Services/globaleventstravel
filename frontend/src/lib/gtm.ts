/** Default container for globaleventstravels.com. Used when PUBLIC_GTM_ID is unset. */
export const DEFAULT_GTM_ID = 'GTM-5TXZGRPD';

const GTM_ID_PATTERN = /^GTM-[A-Z0-9]+$/;

/**
 * Resolve the GTM container id.
 * Unset (or omitted) uses the default. An empty string skips the snippet.
 * Any other value is rendered only when it is a real container id.
 */
export function resolveGtmId(raw: string | undefined = import.meta.env.PUBLIC_GTM_ID): string {
  if (raw === undefined) return DEFAULT_GTM_ID;
  const id = raw.trim();
  if (id === '') return '';
  return GTM_ID_PATTERN.test(id) ? id : '';
}

/** Official GTM loader. Caller wraps this in a script tag. */
export function gtmHeadScript(id: string): string {
  return `(function(w,d,s,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':
new Date().getTime(),event:'gtm.js'});var f=d.getElementsByTagName(s)[0],
j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src=
'https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);
})(window,document,'script','dataLayer','${id}');`;
}

/** Official GTM noscript iframe, placed immediately after the opening body tag. */
export function gtmNoscriptIframe(id: string): string {
  return `<noscript><iframe src="https://www.googletagmanager.com/ns.html?id=${id}" height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>`;
}
