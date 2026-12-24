type AnalyticsProps = Record<string, string | number | boolean | undefined>;

declare global {
  interface Window {
    gtag?: (...args: unknown[]) => void;
    plausible?: (event: string, options?: { props?: AnalyticsProps }) => void;
    dataLayer?: unknown[];
  }
}

/**
 * Fire-and-forget analytics event compatible with both GTM (window.dataLayer)
 * and direct gtag.js / Plausible setups.
 */
export function track(event: string, props: AnalyticsProps = {}): void {
  if (typeof window === 'undefined') return;
  try {
    if (typeof window.gtag === 'function') {
      window.gtag('event', event, props);
    } else {
      window.dataLayer = window.dataLayer || [];
      window.dataLayer.push({ event, ...props });
    }
    window.plausible?.(event, { props });
  } catch {
    // analytics must never break the page
  }
}

export function trackWhatsAppLeadClick(props: AnalyticsProps = {}): void {
  track('whatsapp_lead_click', props);
}
