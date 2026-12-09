"""Nodes for planning, writing, judging, and revising bedtime stories."""

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import BaseMessage
from langgraph.types import interrupt
from pydantic import BaseModel, Field

from agent.state import StoryState
from prompts.judges import (
    AGE_APPROPRIATENESS_PROMPT,
    BEDTIME_SUITABILITY_PROMPT,
    CREATIVITY_PROMPT,
    NARRATIVE_PROMPT,
    SAFETY_PROMPT,
)
from prompts.nodes import (
    DRAFT_OPENING_PROMPT,
    DRAFT_SEGMENTS_PROMPT,
    PLAN_STORY_PROMPT,
    PREPARE_REVISION_PROMPT,
    REVISE_SEGMENT_PROMPT,
    REVISE_STORY_PROMPT,
    WRITE_STORY_PROMPT,
)
from settings import (
    HARD_GATES,
    MAX_JUDGE_REVISIONS,
    MAX_PARTS,
    MODEL_NAME,
    SCORE_THRESHOLD,
    SCORED_DIMENSIONS,
)


class StoryPlan(BaseModel):
    """Title and rough plot for a bedtime story."""

    title: str
    plot: str


class JudgeVerdict(BaseModel):
    """Score and notes from one story judge."""

    score: int = Field(ge=1, le=5)
    issues: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)


class OpeningDraft(BaseModel):
    """Title and first part of an interactive story."""

    title: str
    segment: str
    question: str
    options: list[str]


class SegmentDraft(BaseModel):
    """One later part of an interactive story."""

    segment: str
    question: str
    options: list[str]


def get_chat_model() -> ChatAnthropic:
    """Return the Claude chat model named in settings."""
    return ChatAnthropic(model=MODEL_NAME)


def describe_personalization(state: StoryState) -> str:
    """Return the child's personalization lines, or none when nothing was given."""
    personalization = state.get("personalization") or {}
    details = [
        f"{key}: {value}"
        for key, value in personalization.items()
        if key.strip() and value.strip()
    ]
    return "\n".join(details) if details else "none"


def describe_child_age(state: StoryState) -> str:
    """Return the child's age for a prompt, or the 5-to-10 range when it is missing."""
    age = state.get("age")
    if isinstance(age, int):
        return str(age)
    return "unspecified, within ages 5 to 10"


def message_text(message: BaseMessage) -> str:
    """Return the text of a chat response."""
    content = message.content
    if isinstance(content, str):
        return content
    texts: list[str] = []
    for block in content:
        if isinstance(block, str):
            texts.append(block)
        elif isinstance(block, dict):
            text = block.get("text")
            if isinstance(text, str):
                texts.append(text)
    return "".join(texts)


def plan_story(state: StoryState) -> dict[str, str]:
    """Create a title and rough plot from the child's prompt, theme, and personalization."""
    planner = get_chat_model().with_structured_output(StoryPlan)
    personalization = state.get("personalization") or {}
    details = [
        f"{key}: {value}"
        for key, value in personalization.items()
        if key.strip() and value.strip()
    ]
    detail_text = "\n".join(details) if details else "none"
    request = (
        f"Child's age: {describe_child_age(state)}\n\n"
        f"Theme: {state.get('theme', '')}\n\n"
        f"Personalization:\n{detail_text}\n\n"
        f"Child's request: {state['prompt']}"
    )
    plan = planner.invoke(
        [
            ("system", PLAN_STORY_PROMPT),
            ("user", request),
        ]
    )
    if not isinstance(plan, StoryPlan):
        raise TypeError("Story planner did not return a title and plot.")
    return {"title": plan.title, "plot": plan.plot}


def write_story(state: StoryState) -> dict[str, str]:
    """Write the full story from the title and plot."""
    request = (
        f"Child's age: {describe_child_age(state)}\n\n"
        f"Title: {state.get('title', '')}\n\n"
        f"Plot: {state.get('plot', '')}\n\n"
        f"Child's request: {state.get('prompt', '')}"
    )
    response = get_chat_model().invoke(
        [
            ("system", WRITE_STORY_PROMPT),
            ("user", request),
        ]
    )
    return {"story": message_text(response)}


def segment_context(state: StoryState) -> str:
    """Return the age, theme, personalization, and request shared by segment writers."""
    return (
        f"Child's age: {describe_child_age(state)}\n\n"
        f"Theme: {state.get('theme', '')}\n\n"
        f"Personalization:\n{describe_personalization(state)}\n\n"
        f"Child's request: {state.get('prompt', '')}"
    )


def part_note(part_number: int) -> str:
    """Tell the writer whether this part must end the story."""
    if part_number >= MAX_PARTS:
        return (
            f"This is part {part_number} of {MAX_PARTS}, and it is the final part. "
            "End calmly for sleep. Leave the question empty and return no options."
        )
    return (
        f"This is part {part_number} of {MAX_PARTS}. "
        "It is not the ending. Ask one gentle question and give two options."
    )


def clean_options(options: list[str], finished: bool) -> list[str]:
    """Return the choices for this part. A finished story has none."""
    if finished:
        return []
    return [option.strip() for option in options if option.strip()]


def append_part(story: str, segment: str) -> tuple[str, int]:
    """Append a segment and return the full story and where the segment starts."""
    text = segment.strip()
    if not story.strip():
        return text, 0
    opening = story.rstrip()
    return f"{opening}\n\n{text}", len(opening) + 2


def replace_ending(opening: str, segment: str) -> tuple[str, int]:
    """Replace everything after a fixed opening and return the segment start."""
    text = segment.strip()
    return opening + text, len(opening)


def segment_fields(
    draft: OpeningDraft | SegmentDraft, part_number: int
) -> tuple[str, str, list[str], bool]:
    """Return the segment text, question, choices, and whether the story is finished."""
    finished = part_number >= MAX_PARTS
    question = "" if finished else draft.question.strip()
    return (
        draft.segment.strip(),
        question,
        clean_options(draft.options, finished),
        finished,
    )


def draft_opening(state: StoryState) -> dict[str, str | int | bool | list[str]]:
    """Write the first segment and a title taken from that opening."""
    writer = get_chat_model().with_structured_output(OpeningDraft)
    request = f"{segment_context(state)}\n\n{part_note(1)}"
    draft = writer.invoke(
        [
            ("system", DRAFT_OPENING_PROMPT),
            ("user", request),
        ]
    )
    if not isinstance(draft, OpeningDraft):
        raise TypeError("Opening writer did not return a segment.")
    segment, question, choices, finished = segment_fields(draft, 1)
    return {
        "title": draft.title.strip(),
        "segment": segment,
        "story": segment,
        "question": question,
        "choices": choices,
        "is_complete": finished,
        "part_count": 1,
        "segment_start": 0,
        "judge_revision_count": 0,
    }


def draft_segments(state: StoryState) -> dict[str, str | int | bool | list[str]]:
    """Write the next segment from the child's choice, without a new title."""
    writer = get_chat_model().with_structured_output(SegmentDraft)
    part_number = state.get("part_count", 1) + 1
    request = (
        f"{segment_context(state)}\n\n"
        f"Title: {state.get('title', '')}\n\n"
        f"Story so far:\n{state.get('story', '')}\n\n"
        f"Question: {state.get('question', '')}\n\n"
        f"Child's choice: {state.get('selected_choice', '')}\n\n"
        f"{part_note(part_number)}"
    )
    draft = writer.invoke(
        [
            ("system", DRAFT_SEGMENTS_PROMPT),
            ("user", request),
        ]
    )
    if not isinstance(draft, SegmentDraft):
        raise TypeError("Segment writer did not return a segment.")
    segment, question, choices, finished = segment_fields(draft, part_number)
    story, start = append_part(state.get("story", ""), segment)
    return {
        "segment": segment,
        "story": story,
        "question": question,
        "choices": choices,
        "is_complete": finished,
        "part_count": part_number,
        "segment_start": start,
        "judge_revision_count": 0,
    }


def score_dimension(
    state: StoryState, dimension: str, instructions: str
) -> dict[str, dict[str, int | list[str]]]:
    """Ask one judge to score the story and return that judge's partial update."""
    judge = get_chat_model().with_structured_output(JudgeVerdict)
    request = (
        f"Child's age: {describe_child_age(state)}\n\n"
        f"Title: {state.get('title', '')}\n\n"
        f"Child's request: {state.get('prompt', '')}\n\n"
        f"Story:\n{state.get('story', '')}"
    )
    verdict = judge.invoke(
        [
            ("system", instructions),
            ("user", request),
        ]
    )
    if not isinstance(verdict, JudgeVerdict):
        raise TypeError(f"The {dimension} judge did not return a score.")
    return {
        "evaluations": {dimension: verdict.score},
        "judge_issues": {dimension: verdict.issues},
        "judge_suggestions": {dimension: verdict.suggestions},
    }


def judge_safety(state: StoryState) -> dict[str, dict[str, int | list[str]]]:
    """Score violence, fear, inappropriate themes, and harmful messaging."""
    return score_dimension(state, "safety", SAFETY_PROMPT)


def judge_age_appropriateness(
    state: StoryState,
) -> dict[str, dict[str, int | list[str]]]:
    """Score whether the words, sentences, and themes fit the child's age."""
    return score_dimension(state, "age_appropriateness", AGE_APPROPRIATENESS_PROMPT)


def judge_narrative(state: StoryState) -> dict[str, dict[str, int | list[str]]]:
    """Score plot coherence, character consistency, arc, and resolution."""
    return score_dimension(state, "narrative", NARRATIVE_PROMPT)


def judge_creativity(state: StoryState) -> dict[str, dict[str, int | list[str]]]:
    """Score originality and whether the characters and events are interesting."""
    return score_dimension(state, "creativity", CREATIVITY_PROMPT)


def judge_bedtime_suitability(
    state: StoryState,
) -> dict[str, dict[str, int | list[str]]]:
    """Score whether the ending is gentle, reassuring, and calming."""
    return score_dimension(state, "bedtime_suitability", BEDTIME_SUITABILITY_PROMPT)


def collect_feedback(state: StoryState) -> dict[str, str | bool]:
    """Decide whether the story needs revision and consolidate the judges' feedback.

    Safety and age appropriateness are hard gates. Narrative, creativity, and
    bedtime suitability are averaged, and an average below 4 needs revision.
    """
    issues = state.get("judge_issues", {})
    suggestions = state.get("judge_suggestions", {})
    scores = state.get("evaluations", {})

    def notes(name: str) -> tuple[list[str], list[str]]:
        problems = [item.strip() for item in issues.get(name, []) if item.strip()]
        fixes = [item.strip() for item in suggestions.get(name, []) if item.strip()]
        return problems, fixes

    def gate_passed(name: str) -> bool:
        problems, _fixes = notes(name)
        return scores.get(name, 0) >= SCORE_THRESHOLD and not problems

    gates_pass = all(gate_passed(name) for name in HARD_GATES)
    scored_values = [scores.get(name, 0) for name in SCORED_DIMENSIONS]
    average = sum(scored_values) / len(scored_values)
    revision_count = state.get("judge_revision_count", 0)
    ready = (
        gates_pass and average >= SCORE_THRESHOLD
    ) or revision_count >= MAX_JUDGE_REVISIONS

    # Keep only the gates that failed and the scores that pulled the average down.
    lines: list[str] = []
    for name in (*HARD_GATES, *SCORED_DIMENSIONS):
        problems, fixes = notes(name)
        failed_gate = name in HARD_GATES and not gate_passed(name)
        weak_score = name in SCORED_DIMENSIONS and scores.get(name, 0) < SCORE_THRESHOLD
        if not failed_gate and not weak_score:
            continue
        lines.append(f"{name} (score {scores.get(name, 0)})")
        for problem in problems:
            lines.append(f"Issue: {problem}")
        for fix in fixes:
            lines.append(f"Suggestion: {fix}")
    return {
        "revision_suggestion": "\n".join(lines),
        "revision_source": "judge",
        "ready_for_user": ready,
    }


def split_story(story: str, start: int) -> tuple[str, str]:
    """Split a story into the fixed opening and the text from the change point on.

    The opening is empty when the change starts at the beginning.
    """
    point = min(max(start, 0), len(story))
    return story[:point], story[point:]


def revisable_ending(story: str, opening: str) -> tuple[str, str]:
    """Return the opening that still matches the story, and the text after it.

    An opening that is empty or no longer matches leaves the whole story revisable.
    """
    if opening and story.startswith(opening):
        return opening, story[len(opening) :]
    return "", story


def revise_story(state: StoryState) -> dict[str, str | int]:
    """Rewrite the story from the change point, keeping any fixed opening."""
    story = state.get("story", "")
    # Judge notes and whole-story requests leave the opening empty.
    saved_opening = ""
    if state.get("revision_source") != "judge":
        saved_opening = state.get("story_prefix") or ""
    opening, ending = revisable_ending(story, saved_opening)
    if opening:
        story_label = "Story from the change point through the end"
    else:
        story_label = "Story"
    request = (
        f"Child's age: {describe_child_age(state)}\n\n"
        f"{story_label}:\n{ending}\n\n"
        f"Revision:\n{state.get('revision_suggestion', '')}"
    )
    response = get_chat_model().invoke(
        [
            ("system", REVISE_STORY_PROMPT),
            ("user", request),
        ]
    )
    # Join the original opening to the rewritten ending.
    update: dict[str, str | int] = {"story": opening + message_text(response)}
    if state.get("revision_source") == "judge":
        update["judge_revision_count"] = state.get("judge_revision_count", 0) + 1
    return update


def revise_segment(state: StoryState) -> dict[str, str | int | bool | list[str]]:
    """Rewrite the current segment and the choices that follow it."""
    story = state.get("story", "")
    # A judge note revises only the current segment. A user request uses the saved opening.
    if state.get("revision_source") == "judge":
        opening, ending = split_story(story, state.get("segment_start") or 0)
    else:
        opening, ending = revisable_ending(story, state.get("story_prefix") or "")
    part_number = state.get("part_count") or 1
    finished = bool(state.get("is_complete")) or part_number >= MAX_PARTS
    if opening:
        story_label = "Story from the change point through the end"
    else:
        story_label = "Story"
    if finished:
        progress = (
            "The story is complete. Leave the question empty and return no options."
        )
    else:
        progress = "The story is still in progress. Ask one gentle question and give two options."
    request = (
        f"Child's age: {describe_child_age(state)}\n\n"
        f"{story_label}:\n{ending}\n\n"
        f"Revision:\n{state.get('revision_suggestion', '')}\n\n"
        f"{progress}"
    )
    writer = get_chat_model().with_structured_output(SegmentDraft)
    draft = writer.invoke(
        [
            ("system", REVISE_SEGMENT_PROMPT),
            ("user", request),
        ]
    )
    if not isinstance(draft, SegmentDraft):
        raise TypeError("Segment reviser did not return a segment.")
    segment = draft.segment.strip()
    question = "" if finished else draft.question.strip()
    updated, start = replace_ending(opening, segment)
    result: dict[str, str | int | bool | list[str]] = {
        "segment": segment,
        "story": updated,
        "question": question,
        "choices": clean_options(draft.options, finished),
        "is_complete": finished,
        "segment_start": start,
    }
    if state.get("revision_source") == "judge":
        result["judge_revision_count"] = state.get("judge_revision_count", 0) + 1
    return result


def prepare_revision(state: StoryState) -> dict[str, str]:
    """Turn the child's revision request into a suggestion for the reviser."""
    story = state.get("story", "")
    opening, ending = revisable_ending(story, state.get("story_prefix") or "")
    if opening:
        story_text = (
            f"Fixed opening:\n{opening}\n\n"
            f"Story from the change point through the end:\n{ending}"
        )
    else:
        story_text = f"Story:\n{story}"
    request = (
        f"Child's age: {describe_child_age(state)}\n\n"
        f"{story_text}\n\n"
        f"Child's request: {state.get('user_request', '')}"
    )
    response = get_chat_model().invoke(
        [
            ("system", PREPARE_REVISION_PROMPT),
            ("user", request),
        ]
    )
    return {
        "revision_suggestion": message_text(response),
        "revision_source": "user",
    }


def await_user_feedback(state: StoryState) -> dict[str, str]:
    """Pause and hand the story to the user.

    Resume with a chosen option, or with a revision request and the opening that stays unchanged.
    """
    feedback = interrupt(
        {
            "title": state.get("title", ""),
            "story": state.get("story", ""),
            "evaluations": state.get("evaluations", {}),
        }
    )
    if isinstance(feedback, str):
        return {
            "user_request": feedback.strip(),
            "story_prefix": "",
            "resume_kind": "revision",
        }
    if isinstance(feedback, dict) and feedback.get("kind") == "choice":
        choice = feedback.get("choice", "")
        if isinstance(choice, str):
            return {
                "selected_choice": choice.strip(),
                "user_request": choice.strip(),
                "story_prefix": "",
                "resume_kind": "choice",
            }
    if isinstance(feedback, dict):
        request = feedback.get("request", "")
        opening = feedback.get("story_prefix", "")
        if isinstance(request, str) and isinstance(opening, str):
            return {
                "user_request": request.strip(),
                "story_prefix": opening,
                "resume_kind": "revision",
            }
    raise TypeError("User feedback must be a revision request or a chosen option.")
