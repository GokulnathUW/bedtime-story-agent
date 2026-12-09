import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { ArrowLeft, ArrowRight, Wand2, BookPlus } from "lucide-react";
import { paginate, type Paragraph } from "@/lib/paginate";
import type { RevisionTarget } from "@/lib/story-api";
import { CrumpleLoader, WritingLoader } from "./Loaders";
import { MoonLogo, SleepyScene } from "./Illustrations";

interface Props {
  title: string;
  story: string;
  choices: string[];
  isComplete: boolean;
  busy: "continuing" | "revising" | null;
  onChoose: (choice: string) => void;
  onRevise: (instruction: string, target: RevisionTarget) => void;
  onNewStory: () => void;
}

interface Sel {
  start: number;
  end: number;
  text: string;
  rect: DOMRect;
}

type Page = { kind: "text"; paras: Paragraph[] } | { kind: "choices" } | { kind: "end" };

function offsetIn(node: Node, offset: number): number | null {
  const el = node.nodeType === Node.TEXT_NODE ? node.parentElement : (node as Element);
  const p = el?.closest<HTMLElement>("[data-start]");
  if (!p) return null;
  const start = Number(p.dataset["start"]);
  // Count text characters before (node, offset) inside the paragraph.
  const r = document.createRange();
  r.selectNodeContents(p);
  r.setEnd(node, offset);
  return start + r.toString().length;
}

export function StoryBook({
  title,
  story,
  choices,
  isComplete,
  busy,
  onChoose,
  onRevise,
  onNewStory,
}: Props) {
  const pages = useMemo<Page[]>(() => {
    const ps: Page[] = paginate(story).map((paras) => ({ kind: "text", paras }));
    if (isComplete) ps.push({ kind: "end" });
    else if (choices.length > 0 || busy === "continuing") ps.push({ kind: "choices" });
    return ps;
  }, [story, isComplete, choices, busy]);
  const spreadCount = Math.max(1, Math.ceil(pages.length / 2));

  const [spread, setSpread] = useState(0);
  const [dir, setDir] = useState<"next" | "prev">("next");
  const [sel, setSel] = useState<Sel | null>(null);
  const [whole, setWhole] = useState("");
  const [opened, setOpened] = useState(false);
  const pageRef = useRef<HTMLDivElement>(null);

  const go = useCallback(
    (d: 1 | -1) => {
      setSel(null);
      setDir(d === 1 ? "next" : "prev");
      setSpread((current) => Math.max(0, Math.min(spreadCount - 1, current + d)));
    },
    [spreadCount],
  );

  // After a continuation, open the spread where the new part starts; otherwise keep the spread in range.
  const prevStory = useRef(story);
  useEffect(() => {
    const before = prevStory.current;
    prevStory.current = story;
    if (story.length > before.length && story.startsWith(before)) {
      const target = pages.findIndex(
        (pg) => pg.kind === "text" && pg.paras.some((p) => p.start + p.text.length > before.length),
      );
      if (target >= 0) {
        setDir("next");
        setSpread(Math.floor(target / 2));
        return;
      }
    }
    setSpread((current) => Math.min(current, spreadCount - 1));
  }, [story, pages, spreadCount]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement | null;
      if (t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA")) return;
      if (!opened) {
        if (e.key === "ArrowRight" || e.key === "Enter") setOpened(true);
        return;
      }
      if (e.key === "ArrowRight") go(1);
      if (e.key === "ArrowLeft") go(-1);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [go, opened]);

  function onMouseUp() {
    if (busy) return;
    const s = window.getSelection();
    if (!s || s.isCollapsed || s.rangeCount === 0) return;
    const range = s.getRangeAt(0);
    if (!pageRef.current?.contains(range.commonAncestorContainer)) return;
    const a = offsetIn(range.startContainer, range.startOffset);
    const b = offsetIn(range.endContainer, range.endOffset);
    if (a === null || b === null || b <= a) return;
    const text = story.slice(a, b);
    if (!text.trim()) return;
    setSel({ start: a, end: b, text, rect: range.getBoundingClientRect() });
  }

  // Clicking the left page goes back and the right page goes forward (ignored while highlighting text).
  function onPageClick(e: React.MouseEvent<HTMLDivElement>) {
    if (busy || sel) return;
    if ((e.target as HTMLElement).closest("button, input, textarea, a")) return;
    const s = window.getSelection();
    if (s && !s.isCollapsed) return;
    const r = e.currentTarget.getBoundingClientRect();
    go(e.clientX - r.left < r.width / 2 ? -1 : 1);
  }

  function renderPage(page: Page | undefined, pageIndex: number, side: "left" | "right") {
    return (
      <section
        aria-label={page ? `Page ${pageIndex + 1}` : "Blank inside cover"}
        className={`relative flex min-w-0 flex-col px-4 pt-8 pb-11 sm:px-8 lg:px-12 ${
          side === "left" ? "book-page-left" : "book-page-right"
        }`}
      >
        <div className="flex-1">
          {pageIndex === 0 && (
            <h1 className="mb-6 text-center font-quill text-4xl leading-tight text-primary sm:text-5xl">
              {title}
            </h1>
          )}
          {page?.kind === "text" &&
            page.paras.map((p) => (
              <p
                key={p.start}
                data-start={p.start}
                className="mb-5 font-story text-2xl leading-snug sm:text-3xl"
              >
                {sel && sel.end > p.start && sel.start < p.start + p.text.length ? (
                  <Highlighted p={p} s={sel} />
                ) : (
                  p.text
                )}
              </p>
            ))}
          {page?.kind === "choices" &&
            (busy === "continuing" ? (
              <WritingLoader label="Turning the page…" />
            ) : (
              <div className="flex h-full flex-col items-center justify-center gap-5 py-8 text-center">
                <h2 className="font-quill text-4xl text-primary sm:text-5xl">What happens next?</h2>
                {choices.map((c, i) => (
                  <button
                    key={c}
                    onClick={() => onChoose(c)}
                    className={`w-full rounded-2xl px-4 py-3 font-story text-2xl text-ink shadow-pop transition hover:-translate-y-1 ${
                      i % 2 === 0 ? "bg-sunny" : "bg-sky"
                    }`}
                  >
                    {c}
                  </button>
                ))}
              </div>
            ))}
          {page?.kind === "end" && (
            <div className="flex h-full flex-col items-center justify-center gap-8 py-12 text-center">
              <div className="the-end font-quill text-6xl text-primary sm:text-7xl">The End</div>
              <SleepyScene className="h-24 w-full max-w-56" />
              <button
                onClick={onNewStory}
                className="inline-flex items-center gap-2 rounded-full bg-mint px-5 py-3 font-semibold text-ink shadow-pop"
              >
                <BookPlus className="size-5" /> Make another story
              </button>
            </div>
          )}
          {!page && (
            <div className="flex h-full items-center justify-center opacity-20" aria-hidden="true">
              <MoonLogo className="size-24" />
            </div>
          )}
        </div>
        {page && (
          <span className="absolute right-0 bottom-3 left-0 text-center font-story text-lg opacity-50">
            {pageIndex + 1}
          </span>
        )}
      </section>
    );
  }

  if (!opened) {
    return (
      <div className="mx-auto w-full max-w-md">
        <button
          type="button"
          onClick={() => setOpened(true)}
          aria-label={`Open the book: ${title}`}
          className="cover-wiggle relative flex aspect-[3/4] w-full flex-col items-center justify-center gap-6 overflow-hidden rounded-r-[2rem] rounded-l-lg bg-primary p-10 text-center text-primary-foreground shadow-book transition"
        >
          <div className="pointer-events-none absolute inset-y-0 left-0 w-5 bg-ink/25" />
          <div className="pointer-events-none absolute inset-4 left-8 rounded-2xl border-4 border-dashed border-primary-foreground/50" />
          <MoonLogo className="size-24" />
          <h2 className="font-quill text-4xl leading-tight sm:text-5xl">{title}</h2>
          <span className="rounded-full bg-paper px-5 py-2 font-sans text-base font-semibold text-ink shadow-pop">
            Tap to open
          </span>
        </button>
      </div>
    );
  }

  const leftIndex = spread * 2;
  const rightIndex = leftIndex + 1;

  return (
    <div className="mx-auto w-full max-w-5xl">
      <div className="relative">
        <div
          onClick={onPageClick}
          className="book-open book-spread relative min-h-[36rem] cursor-pointer overflow-hidden rounded-lg bg-paper text-ink"
        >
          <div
            ref={pageRef}
            key={`${spread}-${story.length}`}
            onMouseUp={onMouseUp}
            className={`grid min-h-[36rem] grid-cols-2 ${dir === "next" ? "page-next" : "page-prev"}`}
          >
            {renderPage(pages[leftIndex], leftIndex, "left")}
            {renderPage(pages[rightIndex], rightIndex, "right")}
          </div>
          <div className="book-gutter pointer-events-none absolute inset-y-0 left-1/2 z-10 w-10 -translate-x-1/2" />
        </div>
        {busy === "revising" && <CrumpleLoader />}

        <button
          aria-label="Previous page"
          disabled={spread === 0}
          onClick={() => go(-1)}
          className="absolute -bottom-5 left-2 z-10 grid size-10 place-items-center rounded-full bg-sunny text-ink shadow-pop transition hover:scale-110 disabled:opacity-30 sm:top-1/2 sm:bottom-auto sm:-left-8 sm:size-14 sm:-translate-y-1/2"
        >
          <ArrowLeft className="size-7" />
        </button>
        <button
          aria-label="Next page"
          disabled={spread >= spreadCount - 1}
          onClick={() => go(1)}
          className="absolute -right-2 -bottom-5 z-10 grid size-10 place-items-center rounded-full bg-sunny text-ink shadow-pop transition hover:scale-110 disabled:opacity-30 sm:top-1/2 sm:-right-8 sm:bottom-auto sm:size-14 sm:-translate-y-1/2"
        >
          <ArrowRight className="size-7" />
        </button>
      </div>

      <p className="mt-9 text-center font-story text-xl opacity-60 sm:mt-4" aria-live="polite">
        {rightIndex < pages.length
          ? `Pages ${leftIndex + 1}–${rightIndex + 1}`
          : `Page ${leftIndex + 1}`}{" "}
        of {pages.length}
      </p>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (!whole.trim() || busy) return;
          onRevise(whole.trim(), { type: "whole_story" });
          setWhole("");
        }}
        className="mx-auto mt-6 flex max-w-3xl items-center gap-2 rounded-full bg-paper/95 p-2 pl-5 text-ink shadow-pop"
      >
        <Wand2 className="size-5 shrink-0 text-lilac" />
        <input
          value={whole}
          onChange={(e) => setWhole(e.target.value)}
          disabled={!!busy}
          aria-label="Change the story"
          placeholder="Want to change the story? Tell the storyteller…"
          className="min-w-0 flex-1 bg-transparent py-2 font-story text-2xl outline-hidden"
        />
        <button
          type="submit"
          disabled={!whole.trim() || !!busy}
          className="shrink-0 rounded-full bg-lilac px-5 py-2 font-semibold text-ink disabled:opacity-40"
        >
          Rewrite
        </button>
      </form>
      <p className="mt-2 text-center text-sm opacity-75">
        Tip: highlight any words in the book to change just that part. Tap the left or right page,
        or use ← →, to turn pages.
      </p>

      {sel && (
        <SelectionBox
          sel={sel}
          onClose={() => setSel(null)}
          onSubmit={(text) => {
            onRevise(text, {
              type: "selection",
              start_offset: sel.start,
              end_offset: sel.end,
              selected_text: sel.text,
            });
            setSel(null);
          }}
        />
      )}
    </div>
  );
}

function Highlighted({ p, s }: { p: Paragraph; s: Sel }) {
  const a = Math.max(0, s.start - p.start);
  const b = Math.min(p.text.length, s.end - p.start);
  return (
    <>
      {p.text.slice(0, a)}
      <mark className="rounded bg-highlight px-0.5 text-ink">{p.text.slice(a, b)}</mark>
      {p.text.slice(b)}
    </>
  );
}

function SelectionBox({
  sel,
  onClose,
  onSubmit,
}: {
  sel: Sel;
  onClose: () => void;
  onSubmit: (t: string) => void;
}) {
  const [text, setText] = useState("");
  const ref = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const [pos, setPos] = useState<{ top: number; left: number } | null>(null);

  // Place the box below the selection, or above it when there is no room, never over it.
  useLayoutEffect(() => {
    const h = ref.current?.offsetHeight ?? 64;
    const w = ref.current?.offsetWidth ?? 320;
    const gap = 12;
    const below = sel.rect.bottom + gap;
    const top = below + h < window.innerHeight ? below : Math.max(8, sel.rect.top - gap - h);
    const left = Math.min(
      Math.max(8, sel.rect.left + sel.rect.width / 2 - w / 2),
      window.innerWidth - w - 8,
    );
    setPos({ top, left });
    window.getSelection()?.removeAllRanges();
    inputRef.current?.focus();
  }, [sel]);

  useEffect(() => {
    const down = (e: MouseEvent) => {
      if (!ref.current?.contains(e.target as Node)) onClose();
    };
    const scroll = () => onClose();
    document.addEventListener("mousedown", down);
    window.addEventListener("scroll", scroll, { passive: true });
    return () => {
      document.removeEventListener("mousedown", down);
      window.removeEventListener("scroll", scroll);
    };
  }, [onClose]);

  return (
    <div
      ref={ref}
      role="dialog"
      aria-label="Change selected text"
      style={{ top: pos?.top ?? -9999, left: pos?.left ?? -9999 }}
      className="fixed z-40 w-80 rounded-2xl border-4 border-lilac bg-paper p-2 text-ink shadow-pop"
    >
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (text.trim()) onSubmit(text.trim());
        }}
        className="flex items-center gap-2"
      >
        <Wand2 className="ml-1 size-4 shrink-0 text-lilac" />
        <input
          ref={inputRef}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => e.key === "Escape" && onClose()}
          aria-label="How should this part change?"
          placeholder="Change this part to…"
          className="min-w-0 flex-1 bg-transparent py-1.5 font-story text-xl outline-hidden"
        />
      </form>
    </div>
  );
}
