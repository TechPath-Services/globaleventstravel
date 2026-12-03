import MarkdownIt from 'markdown-it';
import type Token from 'markdown-it/lib/token.mjs';

export interface ContentHeading {
  id: string;
  label: string;
}

/** Question and answer text as it is shown on the page, without markup. */
export interface VisibleFaq {
  question: string;
  answer: string;
}

export interface RenderedBlogContent {
  html: string;
  headings: ContentHeading[];
  faqs: VisibleFaq[];
}

function getInlineText(token: Token | undefined): string {
  if (!token) return '';

  if (!token.children) {
    return token.content;
  }

  return token.children
    .filter((child) => ['text', 'code_inline', 'image'].includes(child.type))
    .map((child) => child.content)
    .join('')
    .trim();
}

function decodeHtmlEntities(value: string): string {
  return value
    .replace(/&nbsp;/gi, ' ')
    .replace(/&amp;/gi, '&')
    .replace(/&lt;/gi, '<')
    .replace(/&gt;/gi, '>')
    .replace(/&quot;/gi, '"')
    .replace(/&#39;|&apos;/gi, "'")
    .replace(/&#(\d+);/g, (_, code: string) => String.fromCodePoint(Number(code)))
    .replace(/&#x([\da-f]+);/gi, (_, code: string) =>
      String.fromCodePoint(Number.parseInt(code, 16))
    );
}

export function normalizeMarkdownTables(content: string): string {
  const lines = content.split('\n');
  const result: string[] = [];
  let inTable = false;
  let tableHeaderProcessed = false;

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim();
    const isTableRow = line.startsWith('|') && line.endsWith('|');

    if (isTableRow) {
      if (!inTable) {
        inTable = true;
        tableHeaderProcessed = false;
        result.push(lines[i]); 
      } else {
        if (!tableHeaderProcessed) {
          const isDelimiter = /^\|\s*[-:]+\s*(?:\|\s*[-:]+\s*)*\|$/.test(line);
          if (!isDelimiter) {
            const prevCols = result[result.length - 1].split('|').length - 2;
            const delimiter = '|' + Array(Math.max(1, prevCols)).fill('---').join('|') + '|';
            result.push(delimiter);
          } else {
            tableHeaderProcessed = true;
            result.push(lines[i]);
            continue;
          }
          tableHeaderProcessed = true;
        }
        result.push(lines[i]);
      }
    } else if (inTable && line === '') {
      let next = i + 1;
      while (next < lines.length && lines[next].trim() === '') next += 1;
      const nextLine = next < lines.length ? lines[next].trim() : '';
      const nextIsRow = nextLine.startsWith('|') && nextLine.endsWith('|');
      if (nextIsRow) continue;
      inTable = false;
      tableHeaderProcessed = false;
      result.push('');
    } else {
      inTable = false;
      tableHeaderProcessed = false;
      result.push(lines[i]);
    }
  }

  return result.join('\n');
}

function renderMarkdown(content: string): RenderedBlogContent {
  const processedContent = normalizeMarkdownTables(content);
  const headings: ContentHeading[] = [];
  const markdown = new MarkdownIt({
    breaks: true,
    html: true,
    linkify: true,
    typographer: true,
  });

  markdown.renderer.rules.heading_open = (tokens, index, options, _env, renderer) => {
    const token = tokens[index];

    if (token.tag === 'h2') {
      const id = `section-${headings.length}`;
      token.attrSet('id', id);
      headings.push({
        id,
        label: getInlineText(tokens[index + 1]),
      });
    }

    return renderer.renderToken(tokens, index, options);
  };

  return {
    html: markdown.render(processedContent),
    headings,
    faqs: [],
  };
}

export function renderHtmlContent(content: string): RenderedBlogContent {
  const headings: ContentHeading[] = [];
  const html = content.replace(
    /<h2(\s[^>]*)?>([\s\S]*?)<\/h2>/gi,
    (_match, attributes = '', innerHtml: string) => {
      const id = `section-${headings.length}`;
      const label = decodeHtmlEntities(innerHtml.replace(/<[^>]*>/g, '').trim());
      const attributesWithoutId = attributes.replace(/\s+id=(?:"[^"]*"|'[^']*')/i, '');

      headings.push({ id, label });
      return `<h2${attributesWithoutId} id="${id}">${innerHtml}</h2>`;
    }
  );

  return { html, headings, faqs: [] };
}

export function isMarkdownContent(
  content: string,
  contentType?: 'html' | 'markdown'
): boolean {
  const hasHtmlBlocks = /<(?:p|h[1-6]|div|ul|ol|table|blockquote|pre)\b/i.test(content);
  const isLikelyMd =
    !hasHtmlBlocks &&
    /^(?: {0,3}#{1,6}\s| {0,3}(?:[-+*]|\d+\.)\s| {0,3}>\s| {0,3}```|\|)/m.test(content);

  return contentType === 'markdown' || isLikelyMd || (contentType !== 'html' && !hasHtmlBlocks);
}

export function renderContent(
  content: string | undefined | null,
  contentType?: 'html' | 'markdown'
): RenderedBlogContent {
  if (!content) return { html: '', headings: [], faqs: [] };

  return isMarkdownContent(content, contentType) ? renderMarkdown(content) : renderHtmlContent(content);
}
