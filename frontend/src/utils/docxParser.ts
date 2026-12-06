/**
 * Client-Side Word DOCX Parser.
 * Uses standard browser Web APIs (DecompressionStream('deflate-raw'))
 * to extract structured content, headings, paragraphs, and tables directly from DOCX bytes.
 */

export interface ParsedDocxSection {
  heading: string;
  level: number;
  paragraphs: string[];
}

export interface ParsedDocx {
  title: string;
  subtitle?: string;
  metadata: Array<{ label: string; value: string }>;
  sections: ParsedDocxSection[];
  tables: string[][][];
  callouts: string[];
  fullText: string;
  wordCount: number;
  paragraphCount: number;
}

export async function parseDocxFromUrl(url: string): Promise<ParsedDocx | null> {
  try {
    const res = await fetch(url);
    if (!res.ok) return null;
    const arrayBuffer = await res.arrayBuffer();
    return await parseDocxBuffer(arrayBuffer);
  } catch (err) {
    console.warn('Failed to fetch and parse DOCX:', err);
    return null;
  }
}

export async function parseDocxBuffer(buffer: ArrayBuffer): Promise<ParsedDocx | null> {
  try {
    const bytes = new Uint8Array(buffer);
    const targetName = 'word/document.xml';
    const encoder = new TextEncoder();
    const targetBytes = encoder.encode(targetName);

    // Search for local file header for word/document.xml in ZIP
    let headerOffset = -1;
    for (let i = 0; i <= bytes.length - targetBytes.length; i++) {
      let match = true;
      for (let j = 0; j < targetBytes.length; j++) {
        if (bytes[i + j] !== targetBytes[j]) {
          match = false;
          break;
        }
      }
      if (match) {
        headerOffset = i;
        break;
      }
    }

    if (headerOffset < 30) return null;

    const localHeaderStart = headerOffset - 30;
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);

    const compMethod = view.getUint16(localHeaderStart + 8, true);
    const compSize = view.getUint32(localHeaderStart + 18, true);
    const nameLen = view.getUint16(localHeaderStart + 26, true);
    const extraLen = view.getUint16(localHeaderStart + 28, true);

    const dataStart = localHeaderStart + 30 + nameLen + extraLen;
    const compressedBytes = bytes.subarray(dataStart, dataStart + compSize);

    let xmlText = '';
    if (compMethod === 0) {
      // Uncompressed
      xmlText = new TextDecoder().decode(compressedBytes);
    } else if (compMethod === 8) {
      // Deflate
      if (typeof DecompressionStream !== 'undefined') {
        const stream = new Response(compressedBytes).body?.pipeThrough(new DecompressionStream('deflate-raw'));
        if (stream) {
          const decompressedBuffer = await new Response(stream).arrayBuffer();
          xmlText = new TextDecoder().decode(decompressedBuffer);
        }
      }
    }

    if (!xmlText) return null;

    return extractDocxStructure(xmlText);
  } catch (err) {
    console.warn('Docx binary parsing error:', err);
    return null;
  }
}

function extractDocxStructure(xml: string): ParsedDocx {
  const tables: string[][][] = [];
  const callouts: string[] = [];
  const metadata: Array<{ label: string; value: string }> = [];

  // 1. Extract tables
  const tableMatches = xml.match(/<w:tbl[\s>][\s\S]*?<\/w:tbl>/g) || [];
  for (const tbl of tableMatches) {
    const rowMatches = tbl.match(/<w:tr[\s>][\s\S]*?<\/w:tr>/g) || [];
    const tRows: string[][] = [];
    for (const tr of rowMatches) {
      const cellMatches = tr.match(/<w:tc[\s>][\s\S]*?<\/w:tc>/g) || [];
      const rowCells = cellMatches.map(tc => {
        const textMatches = tc.match(/<w:t[\s>][^<]*<\/w:t>|<w:t\/>/g) || [];
        return textMatches.map(t => t.replace(/<[^>]+>/g, '')).join(' ').trim();
      });
      if (rowCells.some(c => c.length > 0)) {
        tRows.push(rowCells);
      }
    }

    if (tRows.length === 1 && tRows[0].length === 1 && tRows[0][0].length > 30) {
      // Single-cell callout quote
      callouts.push(tRows[0][0]);
    } else if (tRows.length > 0) {
      tables.push(tRows);
    }
  }

  // 2. Extract paragraphs outside of tables to avoid duplicates
  const xmlNoTables = xml.replace(/<w:tbl[\s>][\s\S]*?<\/w:tbl>/g, '');
  const pMatches = xmlNoTables.match(/<w:p[\s>][\s\S]*?<\/w:p>/g) || [];

  let title = '';
  let subtitle = '';
  const sections: ParsedDocxSection[] = [];
  let currentHeading = 'Overview';
  let currentLevel = 1;
  let currentParagraphs: string[] = [];

  for (let i = 0; i < pMatches.length; i++) {
    const p = pMatches[i];
    const textMatches = p.match(/<w:t[\s>][^<]*<\/w:t>|<w:t\/>/g) || [];
    const text = textMatches.map(t => t.replace(/<[^>]+>/g, '')).join('').trim();
    if (!text) continue;

    // Check for author / date metadata in early paragraphs
    if (i < 8) {
      const metaMatch = text.match(/^(Author|Organization|Date|Status|Deliverable Status|Version):\s*(.+)$/i);
      if (metaMatch) {
        metadata.push({ label: metaMatch[1], value: metaMatch[2] });
        continue;
      }
    }

    // Check for title (sz >= 40 or Title style)
    const isDocTitle = /<w:sz\s+w:val=\"(?:4[0-9]|5[0-9]|6[0-9])\"/i.test(p) || /<w:pStyle\s+w:val=\"Title\"/i.test(p);
    if (isDocTitle && !title) {
      title = text;
      continue;
    }

    // Check for subtitle (sz between 24 and 30 and italic or subtitle style)
    const isSubtitle = !subtitle && (/<w:i\/>|<w:i\s/i.test(p) || /<w:pStyle\s+w:val=\"Subtitle\"/i.test(p));
    if (title && isSubtitle && i <= 3) {
      subtitle = text;
      continue;
    }

    // Check for section headings:
    // (a) explicit Heading style
    // (b) sz >= 28 with bold
    // (c) numbered headings like "1. Genesis and Founding Vision" or "### Heading"
    const hasHeadingStyle = /<w:pStyle\s+w:val=\"Heading([1-6])\"/i.test(p);
    const hasLargeBold = /<w:sz\s+w:val=\"(?:2[8-9]|3[0-9])\"/i.test(p) && (/<w:b\/>|<w:b\s/i.test(p));
    const isNumberedHeading = /^[0-9]+(\.[0-9]+)*\s+[A-Z]/.test(text) && text.length < 90;

    if (hasHeadingStyle || hasLargeBold || isNumberedHeading) {
      if (currentParagraphs.length > 0) {
        sections.push({ heading: currentHeading, level: currentLevel, paragraphs: currentParagraphs });
        currentParagraphs = [];
      }
      currentHeading = text;
      currentLevel = hasHeadingStyle ? parseInt(p.match(/Heading([1-6])/i)?.[1] || '1', 10) : 2;
    } else {
      currentParagraphs.push(text);
    }
  }

  if (currentParagraphs.length > 0) {
    sections.push({ heading: currentHeading, level: currentLevel, paragraphs: currentParagraphs });
  }

  const allParagraphs = sections.flatMap(s => s.paragraphs);
  const fullText = [title, subtitle, ...sections.flatMap(s => [s.heading, ...s.paragraphs])].filter(Boolean).join('\n\n');
  const wordCount = fullText.split(/\s+/).filter(Boolean).length;

  return {
    title: title || sections[0]?.heading || 'Word Document',
    subtitle,
    metadata,
    sections,
    tables,
    callouts,
    fullText,
    wordCount,
    paragraphCount: allParagraphs.length,
  };
}

