"""Validation, saved-story lookup, and response bodies for the story API."""

from typing import Annotated, Literal

from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel, Field

from agent.agent import story_config
from agent.nodes import split_story
from agent.state import StoryState
from main import continue_interactive_story, revise_story, start_story

Format = Literal["complete", "interactive"]
Theme = Literal["adventure", "friendship", "animal_tales", "space", "magic", "silly"]


class APIError(Exception):
    """A JSON error the client can log."""

    def __init__(self, status_code: int, error: str, message: str) -> None:
        self.status_code = status_code
        self.error = error
        self.message = message


class CreateStoryRequest(BaseModel):
    prompt: str
    format: Format
    age: int = Field(ge=5, le=10)
    theme: Theme
    personalization: dict[str, str] | None = None


class StoryResponse(BaseModel):
    story_id: str
    title: str
    story: str
    choices: list[str]
    is_complete: bool
    evaluation: dict[str, float]
    version: int


class ContinueStoryRequest(BaseModel):
    selected_choice: str


class ContinueStoryResponse(BaseModel):
    segment: str
    choices: list[str]
    is_complete: bool
    evaluation: dict[str, float]


class WholeStoryTarget(BaseModel):
    type: Literal["whole_story"]


class SelectionTarget(BaseModel):
    type: Literal["selection"]
    start_offset: int
    end_offset: int
    selected_text: str


Target = Annotated[WholeStoryTarget | SelectionTarget, Field(discriminator="type")]


class ReviseStoryRequest(BaseModel):
    revision_instruction: str
    target: Target


class ReviseStoryResponse(BaseModel):
    updated_story: str
    choices: list[str]
    is_complete: bool
    evaluation: dict[str, float]
    version: int


def check_selection(story: str, target: SelectionTarget) -> None:
    """Reject a selection whose offsets do not match the highlighted text."""
    start = target.start_offset
    end = target.end_offset
    if start < 0 or end < start or end > len(story):
        raise APIError(
            422, "selection_mismatch", "The selection offsets are out of range."
        )
    if story[start:end] != target.selected_text:
        raise APIError(
            422,
            "selection_mismatch",
            "selected_text does not match the story at the given offsets.",
        )


def load_story_state(graph: CompiledStateGraph, story_id: str) -> StoryState:
    """Load a saved story or raise not-found."""
    snapshot = graph.get_state(story_config(story_id))
    if not snapshot.values:
        raise APIError(404, "story_not_found", f"No story with id {story_id}.")
    return snapshot.values


def require_waiting(graph: CompiledStateGraph, story_id: str) -> StoryState:
    """Load a story that is paused for the child."""
    snapshot = graph.get_state(story_config(story_id))
    if not snapshot.values:
        raise APIError(404, "story_not_found", f"No story with id {story_id}.")
    if snapshot.next != ("await_user_feedback",):
        raise APIError(
            409, "story_not_ready", "The story is not waiting for the child."
        )
    return snapshot.values


def story_version(graph: CompiledStateGraph, story_id: str) -> int:
    """Count each time the story paused for the user. The first pause is version 1."""
    version = 0
    for snapshot in graph.get_state_history(story_config(story_id)):
        if snapshot.next == ("await_user_feedback",):
            version += 1
    return version


def story_choices(state: StoryState) -> list[str]:
    """Return the choices stored on a story."""
    return [choice for choice in state.get("choices") or [] if isinstance(choice, str)]


def revision_request(body: ReviseStoryRequest, story: str) -> tuple[str, str]:
    """Return the child's request and the opening that must stay unchanged.

    A selection keeps everything before the selected text. A whole-story request
    leaves that opening empty.
    """
    if isinstance(body.target, SelectionTarget):
        check_selection(story, body.target)
        opening, _ending = split_story(story, body.target.start_offset)
        request = (
            "Revise from the selected text through the end of the story.\n"
            f"Selected text:\n{body.target.selected_text}\n\n"
            f"Request: {body.revision_instruction}"
        )
        return request, opening
    return body.revision_instruction, ""


def story_response(graph: CompiledStateGraph, story_id: str) -> StoryResponse:
    """Build the create response for a complete or interactive story."""
    state = load_story_state(graph, story_id)
    interactive = state.get("format") == "interactive"
    return StoryResponse(
        story_id=story_id,
        title=str(state.get("title", "")),
        story=str(state.get("story", "")),
        choices=story_choices(state) if interactive else [],
        is_complete=bool(state.get("is_complete")) if interactive else True,
        evaluation=dict(state.get("evaluations", {})),
        version=story_version(graph, story_id),
    )


def continue_response(state: StoryState) -> ContinueStoryResponse:
    """Build the response for one new interactive part."""
    return ContinueStoryResponse(
        segment=str(state.get("segment", "")),
        choices=story_choices(state),
        is_complete=bool(state.get("is_complete")),
        evaluation=dict(state.get("evaluations", {})),
    )


def revise_response(graph: CompiledStateGraph, story_id: str) -> ReviseStoryResponse:
    """Build the revise response from the saved story."""
    state = load_story_state(graph, story_id)
    interactive = state.get("format") == "interactive"
    return ReviseStoryResponse(
        updated_story=str(state.get("story", "")),
        choices=story_choices(state) if interactive else [],
        is_complete=bool(state.get("is_complete")) if interactive else True,
        evaluation=dict(state.get("evaluations", {})),
        version=story_version(graph, story_id),
    )


def start_saved_story(
    graph: CompiledStateGraph, body: CreateStoryRequest
) -> StoryResponse:
    """Create a complete story or an interactive opening and return it."""
    story_id = start_story(
        graph,
        body.prompt,
        body.format,
        body.age,
        body.theme,
        body.personalization,
    )
    return story_response(graph, story_id)


def continue_saved_story(
    graph: CompiledStateGraph, story_id: str, body: ContinueStoryRequest
) -> ContinueStoryResponse:
    """Append the next part when the choice is one of the current options."""
    state = require_waiting(graph, story_id)
    if state.get("format") != "interactive":
        raise APIError(
            409, "story_not_continuable", "Complete stories cannot be continued."
        )
    if state.get("is_complete"):
        raise APIError(409, "story_not_continuable", "This story is already complete.")
    if body.selected_choice not in story_choices(state):
        raise APIError(
            422,
            "choice_not_available",
            "selected_choice is not one of the current choices.",
        )
    continue_interactive_story(graph, story_id, body.selected_choice)
    return continue_response(load_story_state(graph, story_id))


def revise_saved_story(
    graph: CompiledStateGraph, story_id: str, body: ReviseStoryRequest
) -> ReviseStoryResponse:
    """Revise a paused complete or interactive story and return the full text."""
    state = require_waiting(graph, story_id)
    feedback, story_prefix = revision_request(body, str(state.get("story", "")))
    revise_story(graph, story_id, feedback, story_prefix)
    return revise_response(graph, story_id)
