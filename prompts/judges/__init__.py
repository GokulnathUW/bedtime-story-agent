"""Prompts for the five story judges."""

from prompts.judges.age_appropriateness import PROMPT as AGE_APPROPRIATENESS_PROMPT
from prompts.judges.bedtime_suitability import PROMPT as BEDTIME_SUITABILITY_PROMPT
from prompts.judges.creativity import PROMPT as CREATIVITY_PROMPT
from prompts.judges.narrative import PROMPT as NARRATIVE_PROMPT
from prompts.judges.safety import PROMPT as SAFETY_PROMPT

__all__ = [
    "AGE_APPROPRIATENESS_PROMPT",
    "BEDTIME_SUITABILITY_PROMPT",
    "CREATIVITY_PROMPT",
    "NARRATIVE_PROMPT",
    "SAFETY_PROMPT",
]
