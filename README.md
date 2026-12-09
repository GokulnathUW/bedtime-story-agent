# Kanaali Tales

Kanaali Tales generates personalized bedtime stories for children aged 5–10. The frontend sends requests to a FastAPI backend, which runs a LangGraph-based agent to plan, write, evaluate, and revise stories.

The application supports two story formats:

- **Complete:** generates and returns the full story in one response.
- **Interactive:** generates a story in parts, allowing the child to choose what happens next.

## Table of Contents

1. [Getting Started](#getting-started)
2. [How to Use Kanaali Tales](#how-to-use-kanaali-tales)
3. [How the System Is Organized](#how-the-system-is-organized)
4. [Agent Workflow](#agent-workflow)
5. [Story Formats](#story-formats)
6. [User-Requested Revisions](#user-requested-revisions)
7. [Persistence](#persistence)
8. [API](#api)

## Getting Started

Kanaali Tales has a frontend and a FastAPI backend. The backend uses Anthropic Claude Haiku 5.5 for its language-model steps and SQLite to persist LangGraph state.

To run the application locally:

1. Clone the repository.
2. Move into the repository directory.
3. Create `.env` from `.env.example`.
4. Replace the API key in `.env` with your Anthropic API key.
5. Run `./start.sh`.

`./start.sh` opens the app in your browser. You do not need to do anything else.

## How to Use Kanaali Tales

1. **Create a story:** Enter a story prompt, choose the child's age (5–10), select a theme, and optionally provide personalization details such as the child's name.
2. **Choose a story format:**
   - **Complete:** Generate and receive the full story in one response.
   - **Interactive:** Receive the opening segment and two choices. Select a choice to generate the next segment, repeating until the final segment.
3. **Read the story:** The app displays the generated text, evaluation information, and—when using interactive mode—the choices available for the next segment.
4. **Request changes:** You can ask Kanaali Tales to revise the story in either of two ways:
   - **Revise the whole story:** Provide an instruction describing what you want changed, such as making a character friendlier or changing the ending.
   - **Revise from a selected passage:** Highlight a passage and provide an instruction. The text before the selection is preserved, while the selected passage and everything after it are rewritten.
5. **Review the revised story:** The updated story is returned with its current choices, completion state, evaluation, and version.

## How the system is organized

The backend separates the API layer from the story-generation workflow.

- **Frontend:** collects the child's request and displays the story, choices, and evaluation.
- **FastAPI:** exposes the story endpoints and invokes the appropriate workflow.
- **LangGraph agent:** coordinates planning, story generation, evaluation, and revision.
- **Anthropic Claude Haiku 5.5:** powers the language-model steps.
- **SQLite checkpointer:** persists LangGraph state. The `story_id` is used as the graph's `thread_id`, allowing a later request to resume the same story.

The API is intentionally small; most of the application's logic lives in the agent.

## Agent workflow

### 1. Story planning

The **Plot Planner** receives the child's prompt, age, selected theme, and optional personalization details.

It produces:
- A story title.
- A concise plot outline with a beginning, middle, and end.

The outline gives the storyteller a consistent direction while leaving room to develop scenes, dialogue, and descriptions.

### 2. Story generation

The **Storyteller** uses the child's request and the planned story to write the narrative.

Its behavior depends on the selected format:

- In complete mode, it writes the full story.
- In interactive mode, it writes the opening or the next segment, maintaining continuity with the story so far and providing choices when the story is not finished.

### 3. Parallel evaluation

After story text is generated, five independent judges evaluate it. Each judge focuses on one dimension:

| Judge | What it evaluates |
|---|---|
| Safety | Unsafe, frightening, or otherwise inappropriate content and harmful messaging |
| Age appropriateness | Vocabulary, sentence complexity, concepts, and themes for the child's age |
| Narrative coherence | Plot progression, continuity, character consistency, and resolution |
| Creativity | Originality, imagination, distinctive characters, and memorable details |
| Bedtime suitability | Emotional tone and whether the ending is calming and reassuring |

The judges return a score from 1 to 5, along with issues and suggestions. They evaluate their assigned dimension rather than making the overall approval decision.

### 4. Evaluation aggregation

The **Aggregator** combines the five judge results and makes the overall decision.

- Safety and age appropriateness are hard requirements; a weak result in either dimension cannot be offset by high scores elsewhere.
- The other three dimensions contribute to the remaining quality assessment.
- If the story does not meet the acceptance criteria, it is sent for revision.

This keeps the individual evaluations focused while giving the workflow one place to make the final decision.

### 5. Automatic story revision

The **Story Reviser** receives the current story and the judges' feedback. It revises the story to address the identified issues while preserving the original request, plot, and details that are already working.

The revised story is evaluated again. This evaluation-and-revision cycle is bounded to a maximum of three automatic revisions.

Once the story meets the acceptance criteria, it is returned to the frontend.

## Story formats

### Complete story

Complete mode returns a finished story in one request.

1. The Plot Planner creates the title and plot outline.
2. The Storyteller writes the full story.
3. The five judges evaluate the story in parallel.
4. The Aggregator decides whether it meets the quality criteria.
5. If it does not, the Story Reviser updates it and sends it back for evaluation. This loop is limited to three automatic revisions.
6. The approved story is returned with an empty choices list and `is_complete: true`.

### Interactive story

Interactive mode presents the story in parts rather than returning the entire narrative at once.

1. The agent creates the opening, including the title and two choices.
2. The frontend displays the opening and choices to the child.
3. The child selects one of the available choices.
4. The continuation request resumes the same story and generates the next segment using the existing story context and selected choice.
5. The process repeats until the third and final part is generated.
6. The final part has no further choices and sets `is_complete: true`.

The continuation endpoint returns the new segment, not the entire accumulated story. The stored story is maintained by joining the parts with a blank line.

```mermaid
flowchart TD
    A[Frontend]

    subgraph API[FastAPI endpoints]
        B[POST /stories]
        C[POST /stories/story_id/continue]
        D[POST /stories/story_id/revise]
    end

    A -->|1. Create interactive story| B
    A -->|2. Continue story with selected choice| C
    A -->|3. Submit revision request| D

    B --> E[Plot Planner]
    E --> F[Storyteller]
    F --> G[Judges]
    G --> H[Aggregator]
    H -->|Approved| I[Return opening segment and choices]
    H -->|Revision needed| J[Story Reviser]
    J --> G

    C --> F
    F --> G

    D --> K[Revision Planner]
    K --> J
```

## User-requested revisions

A child can ask to revise either the whole story or a selected passage.

The **Revision Planner** interprets the child's instruction in the context of the existing story and turns it into an actionable revision plan. The **Story Reviser** applies that plan while preserving unrelated story details and maintaining continuity.

- **Whole-story revision:** the reviser updates the story according to the child's instruction.
- **Selected-passage revision:** the frontend sends the selection's start and end character offsets, along with the selected text. The text before the selection is preserved; the reviser rewrites from the selected passage through the end of the story.

The revise endpoint returns the updated story and its current choices, completion state, evaluation, and version. In both story formats, child-requested feedback is first interpreted by the Revision Planner, then applied by the Story Reviser.



## Persistence

Story state is persisted in SQLite through the LangGraph SQLite checkpointer.

The `story_id` is passed as the LangGraph `thread_id`. This lets the agent resume the corresponding workflow when the frontend sends a continuation or revision request, rather than starting a new story from scratch.

## API

The frontend communicates with the backend through three endpoints.

### `POST /stories`

Creates either a complete story or an interactive opening.

Example request:

```json
{
  "prompt": "A dragon who is afraid of flying",
  "format": "interactive",
  "age": 7,
  "theme": "adventure",
  "personalization": { "name": "Aarav" }
}
```

`age` must be between 5 and 10. `personalization` is optional. `theme` must be one of `adventure`, `friendship`, `animal_tales`, `space`, `magic`, or `silly`.

The response includes `story_id`, `title`, `story`, `choices`, `is_complete`, `evaluation`, and `version`. Complete stories have `choices: []` and `is_complete: true`. Interactive openings include two choices and have `is_complete: false`. The initial version is `1`.

### `POST /stories/{story_id}/continue`

Continues an interactive story using the child's selected choice.

Example request:

```json
{
  "selected_choice": "Explore the mysterious cave"
}
```

The selected choice must match one of the choices currently offered. The response contains the new `segment`, updated `choices`, `is_complete`, and `evaluation`.

| Status | Error | Meaning |
|---|---|---|
| 404 | `story_not_found` | The story does not exist |
| 409 | `story_not_continuable` | The story is complete or cannot be continued |
| 409 | `story_not_ready` | The story is not waiting for the child's choice |
| 422 | `choice_not_available` | The submitted choice is not currently available |

### `POST /stories/{story_id}/revise`

Revises a complete or interactive story.

Whole-story request:

```json
{
  "revision_instruction": "Make the dragon friendlier",
  "target": { "type": "whole_story" }
}
```

Selected-passage request:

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

The response contains the full `updated_story`, along with `choices`, `is_complete`, `evaluation`, and `version`.

| Status | Error | Meaning |
|---|---|---|
| 404 | `story_not_found` | The story does not exist |
| 409 | `story_not_ready` | The story is not ready to be revised |
| 422 | `selection_mismatch` | The offsets are invalid or the selected text does not match the text at those offsets |
