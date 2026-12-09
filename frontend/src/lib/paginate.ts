export interface Paragraph {
  text: string;
  /** Character offset of this paragraph within the full story text. */
  start: number;
}

/** Split story text into paragraphs, keeping each one's offset in the full text. */
export function toParagraphs(story: string): Paragraph[] {
  const out: Paragraph[] = [];
  const re = /[^\n]+(?:\n(?!\n)[^\n]+)*/g;
  let m: RegExpExecArray | null;
  while ((m = re.exec(story))) {
    if (m[0].trim()) out.push({ text: m[0], start: m.index });
  }
  return out;
}

/** Group paragraphs into pages of roughly `budget` characters (at least one paragraph per page). */
export function paginate(story: string, budget = 480): Paragraph[][] {
  const pages: Paragraph[][] = [];
  let cur: Paragraph[] = [];
  let len = 0;
  for (const p of toParagraphs(story)) {
    if (cur.length > 0 && len + p.text.length > budget) {
      pages.push(cur);
      cur = [];
      len = 0;
    }
    cur.push(p);
    len += p.text.length;
  }
  if (cur.length > 0) pages.push(cur);
  return pages;
}
