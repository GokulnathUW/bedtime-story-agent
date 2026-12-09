"""State for the complete bedtime-story graph."""

from typing import Annotated, Literal, TypedDict

RevisionSource = Literal["judge", "user"]
StoryFormat = Literal["complete", "interactive"]
ResumeKind = Literal["choice", "revision"]


def merge_dicts(left: dict | None, right: dict | None) -> dict:
    """Combine partial dict updates from nodes that run in parallel."""
    merged = dict(left or {})
    merged.update(right or {})
    return merged


class StoryState(TypedDict, total=False):
    """Fields carried through planning, review, and user revision."""

    prompt: str
    age: int
    theme: str
    personalization: dict[str, str]
    title: str
    plot: str
    story: str
    evaluations: Annotated[dict[str, int], merge_dicts]
    judge_issues: Annotated[dict[str, list[str]], merge_dicts]
    judge_suggestions: Annotated[dict[str, list[str]], merge_dicts]
    revision_suggestion: str
    revision_source: RevisionSource
    judge_revision_count: int
    ready_for_user: bool
    user_request: str
    # Text before the change point. Empty when the whole story may change.
    story_prefix: str
    format: StoryFormat
    segment: str
    question: str
    choices: list[str]
    is_complete: bool
    part_count: int
    # Index in story where the current segment begins.
    segment_start: int
    selected_choice: str
    resume_kind: ResumeKind
