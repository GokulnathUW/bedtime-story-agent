import { describe, expect, it } from "vitest";
import { paginate, toParagraphs } from "@/lib/paginate";

describe("story pagination", () => {
  const story = "First para.\n\nSecond para here.\n\nThird.";

  it("keeps each paragraph's offset in the full story so revisions target the right text", () => {
    for (const p of toParagraphs(story)) {
      expect(story.slice(p.start, p.start + p.text.length)).toBe(p.text);
    }
  });

  it("splits into pages by length without losing paragraphs", () => {
    const pages = paginate(story, 15);
    expect(pages.flat().map((p) => p.text)).toEqual(["First para.", "Second para here.", "Third."]);
    expect(pages.length).toBe(3);
  });
});
