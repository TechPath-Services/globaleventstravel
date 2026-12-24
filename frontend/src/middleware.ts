import { defineMiddleware } from 'astro:middleware';

import { seoRedirectsApi } from '@/lib/api';
import { normalizeRedirectPath, resolveRedirect } from '@/lib/seo/redirects';

interface CachedRedirectRule {
  target_url: string;
  status_code: number;
}

const REDIRECT_CACHE_MS = 60_000;
let dbRedirectCache: { expires: number; rules: Map<string, CachedRedirectRule> } | null = null;

async function loadAdminRedirects(): Promise<Map<string, CachedRedirectRule>> {
  const now = Date.now();
  if (dbRedirectCache && dbRedirectCache.expires > now) {
    return dbRedirectCache.rules;
  }
  const rules = new Map<string, CachedRedirectRule>();
  try {
    const rows = await seoRedirectsApi.listActive();
    for (const row of rows) {
      if (!row.source_path || !row.target_url) continue;
      const key = normalizeRedirectPath(row.source_path).toLowerCase();
      rules.set(key, {
        target_url: row.target_url,
        status_code: row.status_code || 301,
      });
    }
  } catch {
    if (dbRedirectCache) return dbRedirectCache.rules;
  }
  dbRedirectCache = { expires: now + REDIRECT_CACHE_MS, rules };
  return rules;
}

export const onRequest = defineMiddleware(async (context, next) => {
  const method = context.request.method.toUpperCase();
  if (method !== 'GET' && method !== 'HEAD') return next();

  const url = new URL(context.request.url);
  const forwardedHost = (context.request.headers.get('x-forwarded-host') || '')
    .split(',')[0]
    .trim()
    .toLowerCase()
    .replace(/:\d+$/, '');
  const host = forwardedHost || url.hostname.toLowerCase();
  if (host === 'www.globaleventstravels.com') {
    const canonical = new URL(`${url.pathname}${url.search}`, 'https://globaleventstravels.com');
    return new Response(null, {
      status: 301,
      headers: {
        Location: canonical.href,
        'Cache-Control': 'public, max-age=86400',
      },
    });
  }

  const rawPath = url.pathname || '/';

  if (!rawPath.startsWith('/_') && !rawPath.startsWith('/@') && !rawPath.startsWith('/api/')) {
    const key = normalizeRedirectPath(rawPath).toLowerCase();
    const adminRules = await loadAdminRedirects();
    const adminHit = adminRules.get(key);
    if (adminHit) {
      const target = adminHit.target_url.startsWith('http')
        ? adminHit.target_url
        : new URL(`${adminHit.target_url}${url.search}`, url.origin).href;
      return new Response(null, {
        status: adminHit.status_code,
        headers: {
          Location: target,
          'Cache-Control': 'public, max-age=300',
        },
      });
    }
  }

  const target = resolveRedirect(url.pathname, url.search);
  if (!target) return next();

  const location = new URL(target, url.origin);
  return new Response(null, {
    status: 301,
    headers: {
      Location: location.href,
      'Cache-Control': 'public, max-age=86400',
    },
  });
});
