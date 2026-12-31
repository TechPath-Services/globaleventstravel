import type { APIRoute } from 'astro';

import { cachedJson } from '@/lib/http-cache';
import { itineraryPdfFilename, resolveItineraryPdfUrl } from '@/lib/itinerary-download';
import type { Trek } from '@/lib/types';

export const prerender = false;

const API_BASE_URL = import.meta.env.PUBLIC_API_BASE_URL || 'http://localhost:8000';
const SLUG_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/i;

async function handleBrochureRequest(slugParam: string | undefined, method: 'GET' | 'HEAD'): Promise<Response> {
  const slug = (slugParam || '').trim().toLowerCase();
  if (!slug || !SLUG_RE.test(slug)) {
    return new Response('Brochure not found', {
      status: 404,
      headers: { 'Cache-Control': 'no-store' },
    });
  }

  let trek: Trek | null = null;
  try {
    const res = await cachedJson(`${API_BASE_URL}/api/v1/treks/${encodeURIComponent(slug)}`);
    if (res.ok && res.body) {
      trek = res.body as Trek;
    }
  } catch (error) {
    console.error('Error fetching trek for brochure:', slug, error);
  }

  const upstreamUrl = resolveItineraryPdfUrl(trek?.itinerary_pdf_url);
  if (!trek || (trek.status && trek.status !== 'published') || !upstreamUrl) {
    return new Response('Brochure not found', {
      status: 404,
      headers: { 'Cache-Control': 'no-store' },
    });
  }

  const filename = itineraryPdfFilename(trek.name, 'trek');
  const lastModifiedDate = trek.updated_at ? new Date(trek.updated_at) : null;
  const lastModifiedHeader =
    lastModifiedDate && !Number.isNaN(lastModifiedDate.getTime())
      ? lastModifiedDate.toUTCString()
      : undefined;

  try {
    const upstream = await fetch(upstreamUrl, {
      method,
      headers: { Accept: 'application/pdf,*/*' },
    });

    if (!upstream.ok) {
      return Response.redirect(upstreamUrl, 302);
    }

    const headers = new Headers({
      'Content-Type': 'application/pdf',
      'Content-Disposition': `inline; filename="${filename}"`,
      'Cache-Control': 'public, max-age=3600, s-maxage=86400',
      'X-Robots-Tag': 'index, follow',
    });
    const contentLength = upstream.headers.get('content-length');
    if (contentLength) headers.set('Content-Length', contentLength);
    if (lastModifiedHeader) headers.set('Last-Modified', lastModifiedHeader);

    return new Response(method === 'HEAD' ? null : upstream.body, {
      status: 200,
      headers,
    });
  } catch (error) {
    console.error('Error proxying brochure PDF:', slug, error);
    return Response.redirect(upstreamUrl, 302);
  }
}

export const GET: APIRoute = async ({ params }) => handleBrochureRequest(params.slug, 'GET');
export const HEAD: APIRoute = async ({ params }) => handleBrochureRequest(params.slug, 'HEAD');

