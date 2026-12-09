"""Prompts for planning, writing, and revising a bedtime story."""

from prompts.nodes.draft_opening import PROMPT as DRAFT_OPENING_PROMPT
from prompts.nodes.draft_segments import PROMPT as DRAFT_SEGMENTS_PROMPT
from prompts.nodes.plan_story import PROMPT as PLAN_STORY_PROMPT
from prompts.nodes.prepare_revision import PROMPT as PREPARE_REVISION_PROMPT
from prompts.nodes.revise_segment import PROMPT as REVISE_SEGMENT_PROMPT
from prompts.nodes.revise_story import PROMPT as REVISE_STORY_PROMPT
from prompts.nodes.write_story import PROMPT as WRITE_STORY_PROMPT

__all__ = [
    "DRAFT_OPENING_PROMPT",
    "DRAFT_SEGMENTS_PROMPT",
    "PLAN_STORY_PROMPT",
    "PREPARE_REVISION_PROMPT",
    "REVISE_SEGMENT_PROMPT",
    "REVISE_STORY_PROMPT",
    "WRITE_STORY_PROMPT",
]
