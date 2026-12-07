/**
 * First-touch campaign parameters for form posts.
 *
 * utm_*, click ids, ref, and the external referrer are stored in sessionStorage
 * so they survive in-site navigation. page URL and title are read at submit time.
 */

export const ATTRIBUTION_STORAGE_KEY = 'get.formAttribution.v1';

const TRACKING_KEYS = [
  'utm_source',
  'utm_medium',
  'utm_campaign',
  'utm_term',
  'utm_content',
  'utm_id',
  'gclid',
  'fbclid',
  'gbraid',
  'wbraid',
] as const;

export interface StoredAttribution {
  referrer: string | null;
  ref: string | null;
  utm_source: string | null;
  utm_medium: string | null;
  utm_campaign: string | null;
  utm_term: string | null;
  utm_content: string | null;
  utm_id: string | null;
  gclid: string | null;
  fbclid: string | null;
  gbraid: string | null;
  wbraid: string | null;
}

export interface FormAttribution extends StoredAttribution {
  page_url: string | null;
  page_title: string | null;
}

declare global {
  interface Window {
    __getFormAttribution?: () => FormAttribution;
  }
}

export function emptyStoredAttribution(): StoredAttribution {
  return {
    referrer: null,
    ref: null,
    utm_source: null,
    utm_medium: null,
    utm_campaign: null,
    utm_term: null,
    utm_content: null,
    utm_id: null,
    gclid: null,
    fbclid: null,
    gbraid: null,
    wbraid: null,
  };
}

export function emptyFormAttribution(): FormAttribution {
  return {
    ...emptyStoredAttribution(),
    page_url: null,
    page_title: null,
  };
}

function clip(value: string | null, limit: number): string | null {
  if (!value) return null;
  const text = value.trim();
  if (!text) return null;
  return text.slice(0, limit);
}

function isExternalReferrer(referrer: string, origin: string): boolean {
  if (!referrer) return false;
  try {
    return new URL(referrer).origin !== origin;
  } catch {
    return false;
  }
}

/** Fill only the tracking keys that are still empty. The first value wins. */
export function mergeFirstTouch(
  stored: StoredAttribution | null,
  params: URLSearchParams,
  referrer: string,
  origin: string,
): StoredAttribution {
  const next: StoredAttribution = { ...(stored ?? emptyStoredAttribution()) };
  for (const key of TRACKING_KEYS) {
    if (!next[key]) {
      next[key] = clip(params.get(key), 255);
    }
  }
  if (!next.ref) {
    const ref = params.get('ref');
    next.ref = ref && /^[\w-]{1,40}$/.test(ref) ? ref : null;
  }
  if (!next.referrer && isExternalReferrer(referrer, origin)) {
    next.referrer = clip(referrer, 2000);
  }
  return next;
}

function readStored(storage: Storage): StoredAttribution | null {
  const raw = storage.getItem(ATTRIBUTION_STORAGE_KEY);
  if (!raw) return null;
  try {
    const parsed = JSON.parse(raw) as Partial<StoredAttribution>;
    return { ...emptyStoredAttribution(), ...parsed };
  } catch {
    return null;
  }
}

export function captureAttribution(): void {
  if (typeof window === 'undefined') return;
  let storage: Storage;
  try {
    storage = window.sessionStorage;
  } catch {
    return;
  }
  const current = readStored(storage);
  const next = mergeFirstTouch(
    current,
    new URLSearchParams(window.location.search),
    document.referrer || '',
    window.location.origin,
  );
  try {
    storage.setItem(ATTRIBUTION_STORAGE_KEY, JSON.stringify(next));
  } catch {
    // Storage can be full or blocked. The form still submits.
  }
}

export function getFormAttribution(): FormAttribution {
  if (typeof window === 'undefined') return emptyFormAttribution();
  try {
    captureAttribution();
    const stored = readStored(window.sessionStorage) ?? emptyStoredAttribution();
    return {
      ...stored,
      page_url: clip(window.location.href, 2000),
      page_title: clip(document.title, 500),
    };
  } catch {
    return emptyFormAttribution();
  }
}
