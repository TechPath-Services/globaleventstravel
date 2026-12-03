export interface ImageSize {
  width: number;
  height: number;
}

const SUCCESS_MS = 60 * 60 * 1000;
const FAILURE_MS = 60 * 1000;

const cache = new Map<string, { at: number; size: ImageSize | null }>();

function u16le(data: Uint8Array, offset: number): number {
  return data[offset] | (data[offset + 1] << 8);
}

function u24le(data: Uint8Array, offset: number): number {
  return data[offset] | (data[offset + 1] << 8) | (data[offset + 2] << 16);
}

function u32be(data: Uint8Array, offset: number): number {
  return (
    (data[offset] << 24) | (data[offset + 1] << 16) | (data[offset + 2] << 8) | data[offset + 3]
  ) >>> 0;
}

function positive(width: number, height: number): ImageSize | null {
  if (!Number.isFinite(width) || !Number.isFinite(height) || width <= 0 || height <= 0) return null;
  if (width > 20000 || height > 20000) return null;
  return { width, height };
}

function pngSize(data: Uint8Array): ImageSize | null {
  if (data.length < 24 || data[0] !== 0x89 || data[1] !== 0x50) return null;
  return positive(u32be(data, 16), u32be(data, 20));
}

function gifSize(data: Uint8Array): ImageSize | null {
  if (data.length < 10 || data[0] !== 0x47 || data[1] !== 0x49) return null;
  return positive(u16le(data, 6), u16le(data, 8));
}

function jpegSize(data: Uint8Array): ImageSize | null {
  if (data.length < 4 || data[0] !== 0xff || data[1] !== 0xd8) return null;
  let offset = 2;
  while (offset + 8 < data.length) {
    if (data[offset] !== 0xff) return null;
    const marker = data[offset + 1];
    if (marker === 0xc0 || marker === 0xc1 || marker === 0xc2) {
      const height = (data[offset + 5] << 8) + data[offset + 6];
      const width = (data[offset + 7] << 8) + data[offset + 8];
      return positive(width, height);
    }
    if (marker === 0xd8 || marker === 0xd9 || (marker >= 0xd0 && marker <= 0xd7)) {
      offset += 2;
      continue;
    }
    const length = (data[offset + 2] << 8) + data[offset + 3];
    if (length < 2) return null;
    offset += 2 + length;
  }
  return null;
}

function webpSize(data: Uint8Array): ImageSize | null {
  if (data.length < 30) return null;
  if (data[0] !== 0x52 || data[1] !== 0x49 || data[8] !== 0x57 || data[9] !== 0x45) return null;
  const chunk = String.fromCharCode(data[12], data[13], data[14], data[15]);
  if (chunk === 'VP8X') return positive(1 + u24le(data, 24), 1 + u24le(data, 27));
  if (chunk === 'VP8 ') return positive(u16le(data, 26) & 0x3fff, u16le(data, 28) & 0x3fff);
  if (chunk === 'VP8L') {
    const bits = (data[21] | (data[22] << 8) | (data[23] << 16) | (data[24] << 24)) >>> 0;
    return positive((bits & 0x3fff) + 1, ((bits >> 14) & 0x3fff) + 1);
  }
  return null;
}

/** Read width and height from a PNG, JPEG, GIF, or WebP header. */
export function imageSizeFromBuffer(data: Uint8Array): ImageSize | null {
  return pngSize(data) || gifSize(data) || jpegSize(data) || webpSize(data);
}

async function readLocal(src: string): Promise<Uint8Array | null> {
  if (!src.startsWith('/') || src.startsWith('//') || src.includes('..')) return null;
  const { readFile } = await import('node:fs/promises');
  const path = await import('node:path');
  const relative = src.replace(/^\/+/, '').split('?')[0];
  try {
    const file = await readFile(path.join(process.cwd(), 'public', relative));
    return new Uint8Array(file.buffer, file.byteOffset, Math.min(file.byteLength, 65536));
  } catch {
    return null;
  }
}

async function readRemote(src: string): Promise<Uint8Array | null> {
  const response = await fetch(src, {
    headers: { Range: 'bytes=0-65535' },
    signal: AbortSignal.timeout(5000),
  });
  if (!response.ok && response.status !== 206) return null;
  return new Uint8Array(await response.arrayBuffer());
}

/**
 * Pixel size of a featured image. Remote files are read from the header only.
 * A miss returns null so callers omit og:image dimensions instead of guessing.
 */
export async function readImageSize(src: string | null | undefined): Promise<ImageSize | null> {
  const key = src?.trim() || '';
  if (!key) return null;
  const cached = cache.get(key);
  if (cached) {
    const maxAge = cached.size ? SUCCESS_MS : FAILURE_MS;
    if (Date.now() - cached.at < maxAge) return cached.size;
  }

  let size: ImageSize | null = null;
  try {
    const bytes = key.startsWith('/') && !key.startsWith('//') ? await readLocal(key) : await readRemote(key);
    size = bytes ? imageSizeFromBuffer(bytes) : null;
  } catch {
    size = null;
  }
  cache.set(key, { at: Date.now(), size });
  return size;
}
