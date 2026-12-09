import { useState } from "react";
import { Plus, Sparkles, X } from "lucide-react";
import type { CreateStoryRequest, StoryFormat, StoryTheme } from "@/lib/story-api";
import { OpenBookArt, PathsArt, ThemeArt } from "./Illustrations";

export const THEMES: { id: StoryTheme; label: string; color: string }[] = [
  { id: "adventure", label: "Brave Adventures", color: "bg-sunny" },
  { id: "friendship", label: "Friends & Kindness", color: "bg-mint" },
  { id: "animal_tales", label: "Animal Tales", color: "bg-primary" },
  { id: "space", label: "Space & Stars", color: "bg-sky" },
  { id: "magic", label: "Magic & Fairytales", color: "bg-lilac" },
  { id: "silly", label: "Silly & Funny", color: "bg-sunny" },
];

const HINTS: [string, string][] = [
  ["e.g. name", "e.g. Aarav"],
  ["e.g. favorite animal", "e.g. rabbit"],
  ["e.g. setting", "e.g. enchanted forest"],
  ["e.g. best friend", "e.g. Maya"],
];

interface Row { key: string; value: string }

export function StoryForm({ onSubmit, error }: { onSubmit: (r: CreateStoryRequest) => void; error: string | null }) {
  const [prompt, setPrompt] = useState("");
  const [format, setFormat] = useState<StoryFormat>("complete");
  const [theme, setTheme] = useState<StoryTheme>("adventure");
  const [age, setAge] = useState(7);
  // Nothing is prefilled; keys are only hinted through placeholders.
  const [rows, setRows] = useState<Row[]>([{ key: "", value: "" }]);

  const updateRow = (i: number, patch: Partial<Row>) =>
    setRows((r) => r.map((row, j) => (j === i ? { ...row, ...patch } : row)));

  function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!prompt.trim()) return;
    const personalization: Record<string, string> = {};
    for (const r of rows) {
      const k = r.key.trim().toLowerCase().replace(/\s+/g, "_");
      if (k && r.value.trim()) personalization[k] = r.value.trim();
    }
    onSubmit({ prompt: prompt.trim(), format, age, theme, personalization: Object.keys(personalization).length ? personalization : null });
  }

  return (
    <form onSubmit={submit} className="mx-auto w-full max-w-3xl rounded-[2rem] bg-paper p-6 text-ink shadow-book sm:p-10">
      <label className="block">
        <span className="text-2xl font-semibold">What should tonight's story be about?</span>
        <textarea
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          required
          rows={3}
          placeholder="A dragon who is afraid of flying…"
          className="mt-3 w-full resize-none rounded-2xl border-4 border-paper-edge bg-background/5 p-4 font-story text-lg outline-hidden focus:border-sky"
        />
      </label>

      <fieldset className="mt-8">
        <legend className="text-xl font-semibold">How do you want to read it?</legend>
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          {([
            ["complete", "Read the whole story", "The full story, start to finish."],
            ["interactive", "Choose your path", "You decide what happens next!"],
          ] as const).map(([id, label, desc]) => (
            <button
              type="button"
              key={id}
              aria-pressed={format === id}
              onClick={() => setFormat(id)}
              className={`flex items-center gap-4 rounded-2xl border-4 p-4 text-left transition hover:-translate-y-0.5 ${format === id ? "border-primary bg-primary/15" : "border-paper-edge"}`}
            >
              {id === "complete" ? <OpenBookArt className="h-14 w-18 shrink-0" /> : <PathsArt className="h-14 w-18 shrink-0" />}
              <div className="min-w-0">
              <div className="text-lg font-semibold">{label}</div>
              <div className="text-sm opacity-70">{desc}</div>
              </div>
            </button>
          ))}
        </div>
      </fieldset>

      <fieldset className="mt-8">
        <legend className="text-xl font-semibold">Pick a story world</legend>
        <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-3">
          {THEMES.map((t) => (
            <button
              type="button"
              key={t.id}
              aria-pressed={theme === t.id}
              onClick={() => setTheme(t.id)}
              className={`rounded-2xl p-3 text-ink shadow-pop transition hover:-translate-y-0.5 ${t.color} ${theme === t.id ? "ring-4 ring-ink" : "opacity-75"}`}
            >
              <ThemeArt theme={t.id} className="mx-auto h-16 w-20" />
              <div className="font-semibold">{t.label}</div>
            </button>
          ))}
        </div>
      </fieldset>

      <label className="mt-8 block">
        <span className="text-xl font-semibold">Age of the reader: <span className="text-primary">{age}</span></span>
        <input
          type="range"
          min={5}
          max={10}
          value={age}
          onChange={(e) => setAge(Number(e.target.value))}
          className="mt-3 w-full accent-primary"
          aria-label="Age"
        />
      </label>

      <fieldset className="mt-8">
        <legend className="text-xl font-semibold">Make it yours</legend>
        <p className="text-sm opacity-70">Add anything you want in the story — a name, a pet, a place…</p>
        <div className="mt-3 space-y-2">
          {rows.map((r, i) => (
            <div key={i} className="grid grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)_auto] gap-2">
              <input
                aria-label={`Detail ${i + 1} name`}
                value={r.key}
                onChange={(e) => updateRow(i, { key: e.target.value })}
                placeholder={HINTS[i % HINTS.length]?.[0]}
                className="min-w-0 rounded-xl border-2 border-paper-edge bg-transparent px-3 py-2 text-sm font-semibold outline-hidden focus:border-sky"
              />
              <input
                aria-label={`Detail ${i + 1} value`}
                value={r.value}
                onChange={(e) => updateRow(i, { value: e.target.value })}
                placeholder={HINTS[i % HINTS.length]?.[1]}
                className="min-w-0 rounded-xl border-2 border-paper-edge bg-transparent px-3 py-2 font-story outline-hidden focus:border-sky"
              />
              <button type="button" aria-label="Remove detail" onClick={() => setRows((rs) => rs.filter((_, j) => j !== i))} className="rounded-xl px-2 opacity-60 hover:opacity-100">
                <X className="size-4" />
              </button>
            </div>
          ))}
        </div>
        <button type="button" onClick={() => setRows((r) => [...r, { key: "", value: "" }])} className="mt-3 inline-flex items-center gap-1 rounded-full border-2 border-dashed border-ink/40 px-4 py-1.5 text-sm font-semibold">
          <Plus className="size-4" /> Add another
        </button>
      </fieldset>

      {error && <p role="alert" className="mt-6 rounded-xl bg-destructive/15 p-3 text-destructive">{error}</p>}

      <button type="submit" className="mt-8 inline-flex w-full items-center justify-center gap-2 rounded-full bg-primary px-6 py-4 text-xl font-bold text-primary-foreground shadow-pop transition hover:-translate-y-0.5 active:translate-y-0.5">
        <Sparkles className="size-6" /> Create my story
      </button>
    </form>
  );
}
