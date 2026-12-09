"""LangGraph that writes a bedtime story and saves its state in SQLite."""

import sqlite3
from pathlib import Path
from typing import Literal

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from agent.nodes import (
    await_user_feedback,
    collect_feedback,
    draft_opening,
    draft_segments,
    judge_age_appropriateness,
    judge_bedtime_suitability,
    judge_creativity,
    judge_narrative,
    judge_safety,
    plan_story,
    prepare_revision,
    revise_segment,
    revise_story,
    write_story,
)
from agent.state import StoryState
from settings import CHECKPOINT_PATH

JUDGES = {
    "judge_safety": judge_safety,
    "judge_age_appropriateness": judge_age_appropriateness,
    "judge_narrative": judge_narrative,
    "judge_creativity": judge_creativity,
    "judge_bedtime_suitability": judge_bedtime_suitability,
}


def route_story_start(state: StoryState) -> Literal["plan_story", "draft_opening"]:
    """Start a complete story with a plot, or an interactive story with its opening."""
    if state.get("format") == "interactive":
        return "draft_opening"
    return "plan_story"


def route_after_feedback(
    state: StoryState,
) -> Literal["await_user_feedback", "revise_story", "revise_segment"]:
    """Send a ready story to the user, or back to the reviser for its format."""
    if state.get("ready_for_user"):
        return "await_user_feedback"
    if state.get("format") == "interactive":
        return "revise_segment"
    return "revise_story"


def route_after_user(
    state: StoryState,
) -> Literal["draft_segments", "prepare_revision"]:
    """Continue an interactive story from a choice, or plan a revision."""
    if state.get("resume_kind") == "choice":
        return "draft_segments"
    return "prepare_revision"


def route_after_prepare(
    state: StoryState,
) -> Literal["revise_story", "revise_segment"]:
    """Send the revision plan to the writer for this story format."""
    if state.get("format") == "interactive":
        return "revise_segment"
    return "revise_story"


def route_to_judges(_state: StoryState) -> list[str]:
    """Score the latest story on every dimension."""
    return list(JUDGES)


def route_after_revision(
    state: StoryState,
) -> Literal["await_user_feedback"] | list[str]:
    """Return a user revision to the user. Send a judge revision back to the judges."""
    if state.get("revision_source") == "user":
        return "await_user_feedback"
    return list(JUDGES)


def open_checkpointer(path: Path | None = None) -> SqliteSaver:
    """Open the SQLite checkpointer that keeps graph state across restarts."""
    database = path or CHECKPOINT_PATH
    database.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(database), check_same_thread=False)
    return SqliteSaver(connection)


def story_config(story_id: str) -> dict[str, dict[str, str]]:
    """Return the LangGraph config for one story.

    The story id is the thread id, so later requests load the same saved state.
    """
    return {"configurable": {"thread_id": story_id}}


def build_story_graph(
    checkpointer: BaseCheckpointSaver | None = None,
) -> CompiledStateGraph:
    """Compile the graph that writes a complete or interactive bedtime story.

    Invoke with the child's request and ``story_config(story_id)``. A complete
    story plans and writes the whole tale. An interactive story drafts one part
    at a time. Both pause in ``await_user_feedback``. Resume a revision with
    ``Command(resume={"kind": "revision", "request": feedback, "story_prefix": opening})``.
    Resume an interactive choice with ``Command(resume={"kind": "choice", "choice": choice})``.
    """
    graph = StateGraph(StoryState)

    # Complete stories plan a plot, then write the whole tale.
    graph.add_node("plan_story", plan_story)
    graph.add_node("write_story", write_story)

    # Interactive stories draft one segment at a time.
    graph.add_node("draft_opening", draft_opening)
    graph.add_node("draft_segments", draft_segments)

    # Five judges score the story in parallel, then one node aggregates them.
    graph.add_node("collect_feedback", collect_feedback)
    for name, node in JUDGES.items():
        graph.add_node(name, node)

    # The reviser matches the format. Both paths share the revision planner.
    graph.add_node("revise_story", revise_story)
    graph.add_node("revise_segment", revise_segment)
    graph.add_node("prepare_revision", prepare_revision)
    graph.add_node("await_user_feedback", await_user_feedback)

    graph.add_conditional_edges(START, route_story_start)
    graph.add_edge("plan_story", "write_story")
    for writer in ("write_story", "draft_opening", "draft_segments"):
        graph.add_conditional_edges(writer, route_to_judges, list(JUDGES))
    for name in JUDGES:
        graph.add_edge(name, "collect_feedback")

    graph.add_conditional_edges(
        "collect_feedback",
        route_after_feedback,
        ["await_user_feedback", "revise_story", "revise_segment"],
    )
    graph.add_conditional_edges(
        "revise_story",
        route_after_revision,
        ["await_user_feedback", *JUDGES],
    )
    graph.add_conditional_edges(
        "revise_segment",
        route_after_revision,
        ["await_user_feedback", *JUDGES],
    )
    graph.add_conditional_edges(
        "await_user_feedback",
        route_after_user,
        ["draft_segments", "prepare_revision"],
    )
    graph.add_conditional_edges(
        "prepare_revision",
        route_after_prepare,
        ["revise_story", "revise_segment"],
    )

    # Save state in SQLite so a story can resume after the process restarts.
    saver = checkpointer or open_checkpointer()
    return graph.compile(checkpointer=saver)
