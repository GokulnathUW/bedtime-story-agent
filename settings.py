import os
from pathlib import Path

from dotenv import load_dotenv

# settings.py lives at the repo root, next to .env
load_dotenv(Path(__file__).resolve().parent / ".env")

# MODEL SETTINGS
ANTHROPIC_API_KEY: str | None = os.getenv("ANTHROPIC_API_KEY")
MODEL_NAME: str = os.getenv("MODEL_NAME", "claude-haiku-5-5")

# STORY SETTINGS
MAX_PARTS: int = int(os.getenv("MAX_PARTS", "3"))

# A score of 4 or 5 clears a hard gate. The scored dimensions use the same bar as an average.
SCORE_THRESHOLD: int = int(os.getenv("SCORE_THRESHOLD", "4"))
# Stop the judge loop after this many revisions even if issues remain.
MAX_JUDGE_REVISIONS: int = int(os.getenv("MAX_JUDGE_REVISIONS", "3"))
# Both must pass or the story goes back for revision.
HARD_GATES: tuple[str, ...] = tuple(
    part.strip()
    for part in os.getenv("HARD_GATES", "safety,age_appropriateness").split(",")
    if part.strip()
)
# These stay on a 1 to 5 scale and are averaged.
SCORED_DIMENSIONS: tuple[str, ...] = tuple(
    part.strip()
    for part in os.getenv(
        "SCORED_DIMENSIONS", "narrative,creativity,bedtime_suitability"
    ).split(",")
    if part.strip()
)

# SQLite file for LangGraph checkpoints. The story id is the thread id.
CHECKPOINT_PATH = Path(
    os.getenv(
        "CHECKPOINT_PATH",
        str(
            Path(__file__).resolve().parent
            / "data"
            / os.getenv("CHECKPOINT_NAME", "story.db")
        ),
    )
)
