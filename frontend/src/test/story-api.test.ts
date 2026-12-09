import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const fetchMock = vi.fn<typeof fetch>();
beforeEach(() => {
  vi.resetModules();
  vi.stubEnv("VITE_STORY_API_URL", "http://localhost:8000");
  fetchMock.mockReset();
  vi.stubGlobal("fetch", fetchMock);
});
afterEach(() => {
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
});

describe("FastAPI story contract", () => {
  it("creates with null personalization on port 8000 without a prefix or authentication", async () => {
    const api = await import("@/lib/story-api");
    const request = {
      prompt: "A dragon",
      format: "complete" as const,
      age: 7,
      theme: "adventure" as const,
      personalization: null,
    };
    const response = {
      story_id: "story-123",
      title: "The Dragon",
      story: "A dragon rested.",
      choices: [],
      is_complete: true,
      evaluation: { safety: 4.5 },
      version: 1,
    };
    fetchMock.mockResolvedValueOnce(new Response(JSON.stringify(response)));
    expect(api.usingMock).toBe(false);
    expect(await api.createStory(request)).toEqual(response);
    expect(fetchMock).toHaveBeenCalledWith("http://localhost:8000/stories", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
    });
  });

  it("sends a continuation's ID only in the URL and reads the segment model", async () => {
    const api = await import("@/lib/story-api");
    const response = {
      segment: "They flew home.",
      choices: [],
      is_complete: true,
      evaluation: { safety: 4.5 },
    };
    fetchMock.mockResolvedValueOnce(new Response(JSON.stringify(response)));
    expect(await api.continueStory("story-123", { selected_choice: "Fly home" })).toEqual(response);
    expect(fetchMock).toHaveBeenCalledWith("http://localhost:8000/stories/story-123/continue", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: '{"selected_choice":"Fly home"}',
    });
  });

  it.each([
    { type: "whole_story" as const },
    { type: "selection" as const, start_offset: 2, end_offset: 8, selected_text: "dragon" },
  ])("sends the $type revision target without a body story ID", async (target) => {
    const api = await import("@/lib/story-api");
    const request = { revision_instruction: "Make it cheerful", target };
    const response = {
      updated_story: "A cheerful dragon.",
      choices: [],
      is_complete: true,
      evaluation: { safety: 4.5 },
      version: 2,
    };
    fetchMock.mockResolvedValueOnce(new Response(JSON.stringify(response)));
    expect(await api.reviseStory("story-123", request)).toEqual(response);
    expect(fetchMock).toHaveBeenCalledWith("http://localhost:8000/stories/story-123/revise", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
    });
  });

  it("normalizes trailing slashes in the configured backend URL", async () => {
    vi.stubEnv("VITE_STORY_API_URL", " http://localhost:8000/ ");
    const api = await import("@/lib/story-api");
    fetchMock.mockResolvedValueOnce(new Response("{}"));
    await api.continueStory("story-123", { selected_choice: "Rest" });
    expect(fetchMock.mock.calls[0]?.[0]).toBe("http://localhost:8000/stories/story-123/continue");
  });

  it("keeps demo mode when no backend URL is configured", async () => {
    vi.stubEnv("VITE_STORY_API_URL", "");
    const api = await import("@/lib/story-api");
    expect(api.usingMock).toBe(true);
  });
});
