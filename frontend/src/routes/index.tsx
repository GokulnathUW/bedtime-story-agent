import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import { StoryForm } from "@/components/story/StoryForm";
import { StoryBook } from "@/components/story/StoryBook";
import { ParentPanel } from "@/components/story/ParentPanel";
import { WritingLoader } from "@/components/story/Loaders";
import { MoonLogo } from "@/components/story/Illustrations";
import {
  continueStory,
  createStory,
  reviseStory,
  usingMock,
  type CreateStoryRequest,
  type Evaluation,
  type RevisionTarget,
} from "@/lib/story-api";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "Kanaali Tales — bedtime stories for kids" },
      { name: "description", content: "Create playful, personalised bedtime storybooks for children aged 5–10." },
      { property: "og:title", content: "Kanaali Tales" },
      { property: "og:description", content: "Create playful, personalised bedtime storybooks for children aged 5–10." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Index,
});

interface StoryState {
  id: string;
  title: string;
  story: string;
  choices: string[];
  isComplete: boolean;
  evaluation: Evaluation;
  version: number;
}

function Index() {
  const [story, setStory] = useState<StoryState | null>(null);
  const [creating, setCreating] = useState(false);
  const [busy, setBusy] = useState<"continuing" | "revising" | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function create(req: CreateStoryRequest) {
    setCreating(true);
    setError(null);
    try {
      const r = await createStory(req);
      setStory({ id: r.story_id, title: r.title, story: r.story, choices: r.choices, isComplete: r.is_complete, evaluation: r.evaluation, version: r.version });
    } catch {
      setError("The storyteller couldn't write that one. Please try again.");
    } finally {
      setCreating(false);
    }
  }

  async function choose(choice: string) {
    if (!story) return;
    setBusy("continuing");
    setError(null);
    try {
      const r = await continueStory(story.id, { selected_choice: choice });
      setStory((s) => s && { ...s, story: `${s.story}\n\n${r.segment}`, choices: r.choices, isComplete: r.is_complete, evaluation: r.evaluation });
    } catch {
      setError("Couldn't continue the story. Please try again.");
    } finally {
      setBusy(null);
    }
  }

  async function revise(instruction: string, target: RevisionTarget) {
    if (!story) return;
    setBusy("revising");
    setError(null);
    try {
      const r = await reviseStory(story.id, { revision_instruction: instruction, target });
      setStory((s) => s && { ...s, story: r.updated_story, choices: r.choices, isComplete: r.is_complete, evaluation: r.evaluation, version: r.version });
    } catch {
      setError("Couldn't rewrite the story. Please try again.");
    } finally {
      setBusy(null);
    }
  }

  return (
    <main className="min-h-screen px-4 pt-8 pb-32 text-foreground">
      <header className="mb-8 text-center">
        <button
          type="button"
          onClick={() => { setStory(null); setError(null); }}
          aria-label="Kanaali Tales home"
          className="mx-auto flex flex-col items-center transition hover:scale-105"
        >
          <MoonLogo className="size-16" />
          <span className="text-4xl font-bold tracking-tight sm:text-5xl">
            Kanaali <span className="text-primary">Tales</span>
          </span>
        </button>
        <p className="mt-2 text-lg opacity-80">Magical bedtime stories, made just for you</p>
        {usingMock && <p className="mt-2 inline-block rounded-full bg-paper/70 px-3 py-1 text-xs">Demo mode · sample stories</p>}
      </header>

      {creating ? (
        <div className="mx-auto max-w-3xl rounded-[2rem] bg-paper text-ink shadow-book">
          <WritingLoader label="Writing your story…" />
        </div>
      ) : story ? (
        <>
          {error && <p role="alert" className="mx-auto mb-4 max-w-3xl rounded-xl bg-destructive/20 p-3 text-center">{error}</p>}
          <StoryBook
            key={story.id}
            title={story.title}
            story={story.story}
            choices={story.choices}
            isComplete={story.isComplete}
            busy={busy}
            onChoose={choose}
            onRevise={revise}
            onNewStory={() => setStory(null)}
          />
          <ParentPanel evaluation={story.evaluation} version={story.version} />
        </>
      ) : (
        <StoryForm onSubmit={create} error={error} />
      )}
    </main>
  );
}
