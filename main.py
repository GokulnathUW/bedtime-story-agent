"""Run the bedtime-story agent."""

import uuid

from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command

from agent.agent import story_config

"""
With 2 more hours, I would have focused on:
1. Stronger evaluations: Add end-to-end evaluations of story quality, including judge effectiveness and consistency.
2. Story history: Improve how users browse and revisit previously generated stories and their revisions.
3. Error handling: Handle LLM failures and unexpected agent workflow errors more gracefully.
"""


def new_story_id() -> str:
    """Return a new story id."""
    return f"st_{uuid.uuid4().hex}"


def start_story(
    graph: CompiledStateGraph,
    prompt: str,
    story_format: str,
    age: int,
    theme: str,
    personalization: dict[str, str] | None,
) -> str:
    """Create a complete story or the opening of an interactive story."""
    if story_format == "interactive":
        return write_interactive_story(graph, prompt, age, theme, personalization)
    return write_complete_story(graph, prompt, age, theme, personalization)


def write_complete_story(
    graph: CompiledStateGraph,
    prompt: str,
    age: int,
    theme: str,
    personalization: dict[str, str] | None,
) -> str:
    """Run the story graph for a new story and return its id.

    The graph plans, writes, and judges the story, then pauses for the child.
    """
    story_id = new_story_id()
    graph.invoke(
        {
            "prompt": prompt,
            "age": age,
            "theme": theme,
            "personalization": personalization or {},
            "format": "complete",
        },
        story_config(story_id),
    )
    return story_id


def revise_story(
    graph: CompiledStateGraph,
    story_id: str,
    feedback: str,
    story_prefix: str = "",
) -> None:
    """Resume a paused complete or interactive story with the child's revision request.

    ``story_prefix`` is the opening that stays unchanged. It is empty for a whole-story revision.
    The graph plans the change, rewrites from that point through the end, and pauses again.
    """
    graph.invoke(
        Command(
            resume={
                "kind": "revision",
                "request": feedback,
                "story_prefix": story_prefix,
            }
        ),
        story_config(story_id),
    )


def write_interactive_story(
    graph: CompiledStateGraph,
    prompt: str,
    age: int,
    theme: str,
    personalization: dict[str, str] | None,
) -> str:
    """Run the story graph for a new interactive story and return its id.

    The graph drafts the opening, judges it, and pauses for the child's choice.
    """
    story_id = new_story_id()
    graph.invoke(
        {
            "prompt": prompt,
            "age": age,
            "theme": theme,
            "personalization": personalization or {},
            "format": "interactive",
        },
        story_config(story_id),
    )
    return story_id


def continue_interactive_story(
    graph: CompiledStateGraph,
    story_id: str,
    choice: str,
) -> None:
    """Resume an interactive story from the child's chosen option.

    The graph drafts the next segment, judges it, and pauses again.
    """
    graph.invoke(
        Command(resume={"kind": "choice", "choice": choice}),
        story_config(story_id),
    )
