// Story API client. Uses the real backend when VITE_STORY_API_URL is set,
// otherwise an in-browser mock with the same request/response shapes.

export type StoryFormat = "complete" | "interactive";
export type StoryTheme = "adventure" | "friendship" | "animal_tales" | "space" | "magic" | "silly";

export type Evaluation = Record<string, number>;

export interface CreateStoryRequest {
  prompt: string;
  /** "complete" = whole story at once, "interactive" = choose-your-path. */
  format: StoryFormat;
  age: number;
  theme: StoryTheme;
  /** null when the reader added no details. */
  personalization: Record<string, string> | null;
}

export interface StoryResponse {
  story_id: string;
  title: string;
  story: string;
  choices: string[];
  is_complete: boolean;
  evaluation: Evaluation;
  version: number;
}

export interface ContinueRequest {
  selected_choice: string;
}

export interface ContinueResponse {
  segment: string;
  choices: string[];
  is_complete: boolean;
  evaluation: Evaluation;
}

export type RevisionTarget =
  | { type: "whole_story" }
  | { type: "selection"; start_offset: number; end_offset: number; selected_text: string };

export interface ReviseRequest {
  revision_instruction: string;
  target: RevisionTarget;
}

export interface ReviseResponse {
  updated_story: string;
  choices: string[];
  is_complete: boolean;
  evaluation: Evaluation;
  version: number;
}

const BASE_URL = ((import.meta.env["VITE_STORY_API_URL"] as string | undefined) ?? "")
  .trim()
  .replace(/\/+$/, "");

async function post<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`Request failed (${res.status})`);
  return (await res.json()) as T;
}

export const usingMock = BASE_URL === "";

export function createStory(req: CreateStoryRequest): Promise<StoryResponse> {
  return usingMock ? mock.create(req) : post("/stories", req);
}
// story_id travels only in the URL, never in the body.
export function continueStory(storyId: string, req: ContinueRequest): Promise<ContinueResponse> {
  return usingMock
    ? mock.cont(storyId, req)
    : post(`/stories/${encodeURIComponent(storyId)}/continue`, req);
}
export function reviseStory(storyId: string, req: ReviseRequest): Promise<ReviseResponse> {
  return usingMock
    ? mock.revise(storyId, req)
    : post(`/stories/${encodeURIComponent(storyId)}/revise`, req);
}

// ---------------- Mock backend ----------------

interface MockStory {
  req: CreateStoryRequest;
  text: string;
  turns: number;
  version: number;
}
const store = new Map<string, MockStory>();
const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));

function evalScores(): Evaluation {
  const s = () => Math.round((3.5 + Math.random() * 1.5) * 10) / 10;
  return {
    age_appropriateness: s(),
    safety: s(),
    creativity: s(),
    reading_level_fit: s(),
    story_coherence: s(),
  };
}

function hero(req: CreateStoryRequest) {
  return req.personalization?.["name"] || "a curious little explorer";
}

function writeStory(req: CreateStoryRequest, extra = ""): string {
  const name = hero(req);
  const p = req.personalization ?? {};
  const friend = p["favorite_animal"]
    ? `a ${p["favorite_animal"]} named Pip`
    : "a tiny firefly named Pip";
  const place = p["setting"] || "a sleepy little village";
  const paras = [
    `Once upon a time, in ${place}, there lived ${name}. Every night, when the moon peeked over the hills, ${name} would wonder about the story that had been whispering in the wind: ${req.prompt.toLowerCase()}.`,
    `One evening, ${name} met ${friend}. "I know where the answer is," Pip squeaked, bouncing up and down. "But it's a little bit scary, and a whole lot of fun." ${name} took a deep breath and nodded.`,
    `Together they tiptoed past giggling mushrooms and humming flowers. The stars blinked down like they were cheering. Every step felt brave, even the wobbly ones.`,
    `At last they found the one who needed help. It was shy and worried, just like ${name} sometimes felt. "It's okay to be scared," ${name} said softly. "Being brave means trying anyway."`,
    `And so, little by little, the worry melted away like snow in the sun. Everyone laughed, and the night was filled with warm, sparkly light.`,
  ];
  if (extra) paras.splice(1, 0, extra);
  if (req.format === "interactive") return paras.slice(0, 2).join("\n\n");
  paras.push(
    `${name} walked home, yawning a great big yawn, and fell asleep with a smile. Goodnight, ${name}. Sweet dreams.`,
  );
  return paras.join("\n\n");
}

const choiceSets = [
  ["Explore the mysterious cave", "Follow the glowing lights"],
  ["Call out a friendly hello", "Hide behind the big oak tree"],
  ["Share a snack with the stranger", "Sing a silly song"],
];

const mock = {
  async create(req: CreateStoryRequest): Promise<StoryResponse> {
    await wait(1400);
    const id = `mock-${Date.now().toString(36)}`;
    const text = writeStory(req);
    store.set(id, { req, text, turns: 0, version: 1 });
    const interactive = req.format === "interactive";
    return {
      story_id: id,
      title: `${hero(req).replace(/^a /, "The ")} and the Starry Night`,
      story: text,
      choices: interactive ? (choiceSets[0] ?? []) : [],
      is_complete: !interactive,
      evaluation: evalScores(),
      version: 1,
    };
  },
  async cont(storyId: string, req: ContinueRequest): Promise<ContinueResponse> {
    await wait(1200);
    const s = store.get(storyId);
    if (!s) throw new Error("Story not found");
    s.turns += 1;
    const name = hero(s.req);
    const done = s.turns >= 3;
    const segment = done
      ? `${name} chose to ${req.selected_choice.toLowerCase()}. It turned out to be the very best idea! Everyone cheered, the moon smiled, and ${name} drifted off to sleep, full of happy dreams. Goodnight!`
      : `${name} decided to ${req.selected_choice.toLowerCase()}. The air sparkled and a soft breeze carried the smell of honey and rain. Something new was waiting just around the corner...`;
    s.text += `\n\n${segment}`;
    return {
      segment,
      choices: done ? [] : (choiceSets[s.turns] ?? []),
      is_complete: done,
      evaluation: evalScores(),
    };
  },
  async revise(storyId: string, req: ReviseRequest): Promise<ReviseResponse> {
    await wait(2600);
    const s = store.get(storyId);
    if (!s) throw new Error("Story not found");
    const t = req.target;
    if (t.type === "selection") {
      s.text =
        s.text.slice(0, t.start_offset) +
        `${t.selected_text} (and, just as you asked, ${req.revision_instruction.toLowerCase()})` +
        s.text.slice(t.end_offset);
    } else {
      s.text = writeStory(s.req, `(Rewritten so that: ${req.revision_instruction}.)`);
      s.turns = 0;
    }
    s.version += 1;
    const interactive = s.req.format === "interactive";
    const complete = !interactive || s.turns >= 3;
    return {
      updated_story: s.text,
      choices: complete ? [] : (choiceSets[s.turns] ?? []),
      is_complete: complete,
      evaluation: evalScores(),
      version: s.version,
    };
  },
};
