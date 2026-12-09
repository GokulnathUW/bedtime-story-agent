# **Kanaali** Tales: Story API Contract

**Version:** 1.0 (matches the frontend as of Dec 8, 2026)
**Frontend client:** `src/lib/story-api.ts`

## Overview

The frontend calls three JSON endpoints on your backend. Set the base URL with the `VITE_STORY_API_URL` environment variable (for example, `https://api.example.com`). If that variable isn't set, the frontend uses a built-in mock with the same shapes.

| Method | Path | Purpose |
|---|---|---|
| POST | `/stories` | Create a new story |
| POST | `/stories/{story_id}/continue` | Continue an interactive story with a chosen option |
| POST | `/stories/{story_id}/revise` | Rewrite the whole story or one selected passage |

## General conventions

- **Content type:** each request sends `Content-Type: application/json`, and each response must be JSON.
- **CORS:** the browser calls the backend directly. Allow the frontend's origin, the `POST` method and the `Content-Type` header, and answer `OPTIONS` preflight requests.
- **Authentication:** none yet.
- **Story text format:** plain text, with paragraphs separated by a blank line (`\n\n`). The frontend uses those breaks to lay out pages.
- **Full story text:** for interactive stories, this is every segment joined with `\n\n`, in order. Revision offsets are measured against this text.
- **Errors:** any non-2xx status makes the frontend show an error. Please return a JSON body such as `{ "error": "story_not_found", "message": "..." }`. The frontend doesn't read it yet, but it helps with debugging.

## Shared types

### `format`

How the story is told. This field replaces the old `mode`.

| Value | Meaning |
|---|---|
| `complete` | The whole story is written in one go |
| `interactive` | Choose-your-path: the story is written in parts, and each part ends with choices |

### `theme`

The story category. This field replaces the old `story_mode`.

| Value | Label shown in the UI (suggested) |
|---|---|
| `adventure` | Adventure |
| `friendship` | Friendship |
| `animal_tales` | Animal Tales |
| `space` | Space |
| `magic` | Magic |
| `silly` | Silly |

### `evaluation`

A flat object mapping metric names to numbers from 0 to 10. The Parent's corner shows every key it receives. These placeholder keys will change once the real metrics are decided:

```json
{
  "age_appropriateness": 9.2,
  "safety": 9.8,
  "creativity": 8.4,
  "reading_level_fit": 8.9,
  "story_coherence": 9.0
}
```

---

## 1. Create a story

`POST /stories`

### Request

```json
{
  "prompt": "A dragon who is afraid of flying",
  "format": "interactive",
  "age": 7,
  "theme": "adventure",
  "personalization": {
    "name": "Aarav",
    "favorite_animal": "rabbit",
    "setting": "enchanted forest"
  }
}
```

| Field | Type | Required | Notes |
|---|---|---|---|
| `prompt` | string | yes | The child's story idea |
| `format` | `"complete"` \| `"interactive"` | yes | |
| `age` | integer | yes | 5 to 10 |
| `theme` | string | yes | One of the `theme` values |
| `personalization` | object of string → string | yes | Free-form keys and values the child enters. It can be `{}`. |

### Response `200`

```json
{
  "story_id": "st_8f3a2c",
  "title": "Aarav and the Brave Little Dragon",
  "story": "Once upon a time...\n\nOne evening...",
  "choices": ["Explore the mysterious cave", "Follow the glowing lights"],
  "is_complete": false,
  "evaluation": { "age_appropriateness": 9.2, "safety": 9.8 },
  "version": 1
}
```

| Field | Type | Notes |
|---|---|---|
| `story_id` | string | Used in later calls |
| `title` | string | Shown on the book cover |
| `story` | string | The full story (`complete`) or the first part (`interactive`) |
| `choices` | string[] | Options for the next part. Must be `[]` when `is_complete` is true. |
| `is_complete` | boolean | Always `true` for `complete` stories. When true, the book ends with "The End". |
| `evaluation` | object | See `evaluation` |
| `version` | integer | Starts at `1` |

---

## 2. Continue an interactive story

`POST /stories/{story_id}/continue`

Only valid for stories created with `format: "interactive"` that aren't complete yet.

### Request

```json
{
  "selected_choice": "Explore the mysterious cave"
}
```

| Field | Type | Required | Notes |
|---|---|---|---|
| `selected_choice` | string | yes | One of the `choices` strings from the previous response, word for word |

### Response `200`

```json
{
  "segment": "Aarav decided to explore the mysterious cave...",
  "choices": ["Follow the glowing lights", "Call for help"],
  "is_complete": false,
  "evaluation": { "age_appropriateness": 9.1, "safety": 9.7 }
}
```

| Field | Type | Notes |
|---|---|---|
| `segment` | string | Only the new part. The frontend appends it to the story with `\n\n`. |
| `choices` | string[] | `[]` when `is_complete` is true |
| `is_complete` | boolean | `true` on the final part |
| `evaluation` | object | Scores for the story so far |

The backend must append `segment` to its stored story the same way (`\n\n` separator), so that revision offsets line up.

### Suggested errors

- `404`: unknown `story_id`
- `409`: the story is `complete`, or is already finished
- `422`: `selected_choice` isn't one of the current choices

---

## 3. Revise a story

`POST /stories/{story_id}/revise`

This works at any time, for both formats. It has two modes:

1. **Whole story:** the child types general feedback in the box under the book.
2. **Selection:** the child highlights text in the book and types an instruction in the pop-up box.

### Request: whole story

```json
{
  "revision_instruction": "Make the dragon friendlier",
  "target": { "type": "whole_story" }
}
```

### Request: selection

```json
{
  "revision_instruction": "Make this part funnier",
  "target": {
    "type": "selection",
    "start_offset": 245,
    "end_offset": 312,
    "selected_text": "The cave was dark and very quiet."
  }
}
```

| Field | Type | Required | Notes |
|---|---|---|---|
| `revision_instruction` | string | yes | What the child wants changed |
| `target.type` | `"whole_story"` \| `"selection"` | yes | |
| `target.start_offset` | integer | selection only | 0-based character index into the full story text, inclusive |
| `target.end_offset` | integer | selection only | Exclusive. `text.slice(start_offset, end_offset) === selected_text`. |
| `target.selected_text` | string | selection only | Sent so the backend can verify the offsets or fall back to matching the text |

### Response `200`

```json
{
  "updated_story": "Once upon a time...\n\n...",
  "choices": ["Follow the glowing lights", "Call for help"],
  "is_complete": false,
  "evaluation": { "age_appropriateness": 9.4, "safety": 9.8 },
  "version": 2
}
```

| Field | Type | Notes |
|---|---|---|
| `updated_story` | string | The **full** story text after revision. It replaces everything the frontend has. |
| `choices` | string[] | For interactive stories, the choices that follow the revised text. `[]` if complete. |
| `is_complete` | boolean | |
| `evaluation` | object | Scores for the revised story |
| `version` | integer | Goes up by 1 with each revision |

### Behaviour notes

- **Selection:** the backend can rewrite just the selected span or the story from that point onwards. Either way, it returns the full `updated_story`.
- **Whole-story revision of an interactive story:** the backend decides whether to keep the progress so far or restart. The mock restarts from the first part. Return the `choices` and `is_complete` that match the new text.
- **Loading animation:** the frontend plays its page-tearing animation until this response arrives, so a slow response is fine.

### Suggested errors

- `404`: unknown `story_id`
- `422`: offsets out of range, or `selected_text` doesn't match the offsets

---

## Changes from the original draft

| Original | Now |
|---|---|
| `mode: "non_interactive"` | `format: "complete"` |
| `mode: "interactive"` | `format: "interactive"` |
| `story_mode` | `theme` |
| `target.type: "from_position"` with `start_offset` | `target.type: "selection"` with `start_offset`, `end_offset` and `selected_text`, or `target.type: "whole_story"` |
| `/stories` returned an id, story and evaluation | It also returns `title`, `choices`, `is_complete` and `version` |
| `/revise` returned `updated_story`, `evaluation` and `version` | It also returns `choices` and `is_complete` |
