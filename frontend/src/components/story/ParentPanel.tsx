import { useState } from "react";
import { ChevronUp, ShieldCheck } from "lucide-react";
import type { Evaluation } from "@/lib/story-api";

const label = (k: string) => k.replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase());

export function ParentPanel({ evaluation, version }: { evaluation: Evaluation; version: number }) {
  const [open, setOpen] = useState(false);
  const entries = Object.entries(evaluation);
  return (
    <aside className="fixed bottom-4 left-4 z-30 w-72 max-w-[calc(100vw-2rem)] rounded-2xl bg-paper text-ink shadow-pop">
      <button
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        className="flex w-full items-center gap-2 px-4 py-3 text-left font-semibold"
      >
        <ShieldCheck className="size-5 shrink-0 text-primary" />
        <span className="min-w-0 flex-1 truncate">Parent's corner</span>
        <ChevronUp className={`size-4 shrink-0 transition ${open ? "" : "rotate-180"}`} />
      </button>
      {open && (
        <div className="space-y-3 px-4 pb-4 text-sm">
          <p className="text-xs opacity-70">
            Story check scores (version {version}). Placeholder metrics.
          </p>
          {entries.length === 0 && <p className="opacity-70">No scores yet.</p>}
          {entries.map(([k, v]) => (
            <div key={k}>
              <div className="flex justify-between">
                <span>{label(k)}</span>
                <span className="font-semibold">{v}/5</span>
              </div>
              <div className="mt-1 h-2 rounded-full bg-paper-edge">
                <div
                  className="h-2 rounded-full bg-mint"
                  style={{ width: `${Math.min(100, Math.max(0, v * 20))}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      )}
    </aside>
  );
}
