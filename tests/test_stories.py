"""Backend tests for creating, continuing, and revising stories without a live model."""

from collections.abc import Iterator
from pathlib import Path
from typing import ClassVar

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
from pydantic import BaseModel

import agent.agent as agent_graph
from agent import nodes
from app import app

JUDGE_NAMES = (
    "safety",
    "age_appropriateness",
    "narrative",
    "creativity",
    "bedtime_suitability",
)


class StubChat:
    """Stand-in for Claude. The suite never calls the live model."""

    calls: ClassVar[list[str]] = []

    def __init__(self) -> None:
        self.schema: type[BaseModel] | None = None

    def with_structured_output(self, schema: type[BaseModel]) -> "StubChat":
        """Remember which structured result the next reply should use."""
        self.schema = schema
        return self

    def invoke(self, messages: list[tuple[str, str]]) -> BaseModel | AIMessage:
        """Return a fixed plan, story, segment, or score for the prompt that was sent."""
        user = messages[-1][1]
        StubChat.calls.append(user)
        schema = self.schema
        if schema is nodes.StoryPlan:
            return nodes.StoryPlan(title="Moon Story", plot="A shy star visits Ada.")
        if schema is nodes.JudgeVerdict:
            if "TOO SCARY" in user:
                return nodes.JudgeVerdict(
                    score=1,
                    issues=["Too frightening."],
                    suggestions=["Make it gentle."],
                )
            return nodes.JudgeVerdict(score=5, issues=[], suggestions=[])
        if schema is nodes.OpeningDraft:
            return nodes.OpeningDraft(
                title="Ada and the Star",
                segment="Ada saw a shy star.",
                question="What should Ada do?",
                options=["Wave hello", "Stay quiet"],
            )
        if schema is nodes.SegmentDraft:
            return _segment_draft(user)
        return AIMessage(content=_plain_reply(user))


def _segment_draft(user: str) -> nodes.SegmentDraft:
    """Return the next interactive part, or a rewritten ending."""
    if "Revision:" in user:
        if "The story is complete" in user:
            return nodes.SegmentDraft(
                segment="A brighter ending.", question="", options=[]
            )
        return nodes.SegmentDraft(
            segment="Ada saw a brighter star.",
            question="What now?",
            options=["Look closer", "Go home"],
        )
    if "final part" in user:
        return nodes.SegmentDraft(segment="They rested.", question="", options=[])
    return nodes.SegmentDraft(
        segment="The star waved back.",
        question="Where next?",
        options=["Home", "Farther"],
    )


def _plain_reply(user: str) -> str:
    """Return story text or a revision plan. A scary request fails the judges once."""
    if "Revision:" in user:
        if "Story from the change point" in user:
            return "A brighter ending."
        return "A gentle story."
    if "Plot:" in user:
        if "scare me" in user:
            return "TOO SCARY"
        return "A complete story.\n\nThe end."
    return "Rewrite the ending so it is brighter."


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """Serve the API against a temporary checkpoint file and the stubbed model."""
    StubChat.calls = []
    monkeypatch.setattr(agent_graph, "CHECKPOINT_PATH", tmp_path / "story.db")
    monkeypatch.setattr(nodes, "get_chat_model", StubChat)
    with TestClient(app) as test_client:
        yield test_client


def create_story(
    client: TestClient, story_format: str, prompt: str = "a shy star"
) -> dict[str, object]:
    """Create a story and return the JSON body."""
    response = client.post(
        "/stories",
        json={
            "prompt": prompt,
            "format": story_format,
            "age": 6,
            "theme": "space",
            "personalization": {"name": "Ada"},
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert isinstance(body, dict)
    return body


def selection(story: str, text: str, instruction: str) -> dict[str, object]:
    """Build a revision body for an exact passage in the saved story."""
    start = story.find(text)
    return {
        "revision_instruction": instruction,
        "target": {
            "type": "selection",
            "start_offset": start,
            "end_offset": start + len(text),
            "selected_text": text,
        },
    }


def test_create_complete_story(client: TestClient) -> None:
    """A complete story comes back finished, scored, and without choices."""
    body = create_story(client, "complete")
    assert body["title"] == "Moon Story"
    assert body["story"] == "A complete story.\n\nThe end."
    assert body["choices"] == []
    assert body["is_complete"] is True
    assert body["version"] == 1
    assert body["evaluation"] == {name: 5 for name in JUDGE_NAMES}
    assert any("name: Ada" in call for call in StubChat.calls)


def test_judges_revise_a_story_before_the_child_sees_it(client: TestClient) -> None:
    """A failing judge rewrites the story, and the child still sees version 1."""
    body = create_story(client, "complete", prompt="scare me")
    assert body["story"] == "A gentle story."
    assert body["version"] == 1
    assert body["evaluation"] == {name: 5 for name in JUDGE_NAMES}
    assert any("TOO SCARY" in call and "Revision:" in call for call in StubChat.calls)


def test_continue_complete_story_is_rejected(client: TestClient) -> None:
    """Continue is only for an interactive story that is still in progress."""
    body = create_story(client, "complete")
    response = client.post(
        f"/stories/{body['story_id']}/continue",
        json={"selected_choice": "Wave hello"},
    )
    assert response.status_code == 409
    assert response.json()["error"] == "story_not_continuable"


def test_revise_complete_story_keeps_text_before_the_selection(
    client: TestClient,
) -> None:
    """A selection rewrites from that point on and leaves the opening unchanged."""
    created = create_story(client, "complete")
    story = str(created["story"])
    response = client.post(
        f"/stories/{created['story_id']}/revise",
        json=selection(story, "The end.", "Make the ending brighter"),
    )
    assert response.status_code == 200
    body = response.json()
    assert body["updated_story"] == "A complete story.\n\nA brighter ending."
    assert body["choices"] == []
    assert body["is_complete"] is True
    assert body["version"] == 2
    revised = [
        call
        for call in StubChat.calls
        if "Revision:" in call and "Story from the change point" in call
    ]
    assert revised
    assert "A complete story." not in revised[-1]
    assert "The end." in revised[-1]


def test_revise_whole_complete_story(client: TestClient) -> None:
    """A whole-story revision may replace the text from the beginning."""
    created = create_story(client, "complete")
    response = client.post(
        f"/stories/{created['story_id']}/revise",
        json={
            "revision_instruction": "Make it gentler",
            "target": {"type": "whole_story"},
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["updated_story"] == "A gentle story."
    assert body["version"] == 2


def test_create_interactive_opening(client: TestClient) -> None:
    """An interactive story starts with one part, a title, and two choices."""
    body = create_story(client, "interactive")
    assert body["title"] == "Ada and the Star"
    assert body["story"] == "Ada saw a shy star."
    assert body["choices"] == ["Wave hello", "Stay quiet"]
    assert body["is_complete"] is False
    assert body["version"] == 1


def test_continue_interactive_story_until_it_ends(client: TestClient) -> None:
    """Each choice appends one part, and the last part ends the story."""
    opened = create_story(client, "interactive")
    story_id = opened["story_id"]
    middle = client.post(
        f"/stories/{story_id}/continue",
        json={"selected_choice": "Wave hello"},
    )
    assert middle.status_code == 200
    assert middle.json() == {
        "segment": "The star waved back.",
        "choices": ["Home", "Farther"],
        "is_complete": False,
        "evaluation": {name: 5 for name in JUDGE_NAMES},
    }
    ending = client.post(
        f"/stories/{story_id}/continue",
        json={"selected_choice": "Home"},
    )
    assert ending.status_code == 200
    assert ending.json()["segment"] == "They rested."
    assert ending.json()["choices"] == []
    assert ending.json()["is_complete"] is True
    again = client.post(
        f"/stories/{story_id}/continue",
        json={"selected_choice": "Home"},
    )
    assert again.status_code == 409
    assert again.json()["error"] == "story_not_continuable"


def test_reject_unknown_choice(client: TestClient) -> None:
    """A choice has to match one of the options from the previous response."""
    opened = create_story(client, "interactive")
    response = client.post(
        f"/stories/{opened['story_id']}/continue",
        json={"selected_choice": "Fly away"},
    )
    assert response.status_code == 422
    assert response.json()["error"] == "choice_not_available"


def test_revise_interactive_story_from_the_selection(client: TestClient) -> None:
    """Revising a later part keeps the earlier parts and returns the full story."""
    opened = create_story(client, "interactive")
    story_id = opened["story_id"]
    client.post(
        f"/stories/{story_id}/continue",
        json={"selected_choice": "Wave hello"},
    )
    story = "Ada saw a shy star.\n\nThe star waved back."
    response = client.post(
        f"/stories/{story_id}/revise",
        json=selection(story, "The star waved back.", "Make this part brighter"),
    )
    assert response.status_code == 200
    body = response.json()
    assert body["updated_story"] == "Ada saw a shy star.\n\nAda saw a brighter star."
    assert body["choices"] == ["Look closer", "Go home"]
    assert body["is_complete"] is False
    assert body["version"] == 3


def test_whole_story_revision_replaces_an_interactive_opening(
    client: TestClient,
) -> None:
    """With no selection, the reviser may replace the story from the start."""
    opened = create_story(client, "interactive")
    response = client.post(
        f"/stories/{opened['story_id']}/revise",
        json={
            "revision_instruction": "Make it shorter",
            "target": {"type": "whole_story"},
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["updated_story"] == "Ada saw a brighter star."
    assert body["choices"] == ["Look closer", "Go home"]
    assert body["is_complete"] is False
    assert body["version"] == 2


def test_revise_finished_story_has_no_choices(client: TestClient) -> None:
    """A finished interactive story stays finished after a revision."""
    opened = create_story(client, "interactive")
    story_id = opened["story_id"]
    client.post(f"/stories/{story_id}/continue", json={"selected_choice": "Wave hello"})
    client.post(f"/stories/{story_id}/continue", json={"selected_choice": "Home"})
    story = "Ada saw a shy star.\n\nThe star waved back.\n\nThey rested."
    response = client.post(
        f"/stories/{story_id}/revise",
        json=selection(story, "They rested.", "Soften the ending"),
    )
    assert response.status_code == 200
    body = response.json()
    assert body["updated_story"] == (
        "Ada saw a shy star.\n\nThe star waved back.\n\nA brighter ending."
    )
    assert body["choices"] == []
    assert body["is_complete"] is True


def test_reject_selection_that_does_not_match(client: TestClient) -> None:
    """Offsets must land on the text the child highlighted."""
    opened = create_story(client, "interactive")
    response = client.post(
        f"/stories/{opened['story_id']}/revise",
        json={
            "revision_instruction": "Change it",
            "target": {
                "type": "selection",
                "start_offset": 0,
                "end_offset": 4,
                "selected_text": "NOPE",
            },
        },
    )
    assert response.status_code == 422
    assert response.json()["error"] == "selection_mismatch"


def test_reject_selection_outside_the_story(client: TestClient) -> None:
    """A selection past the end of the story is rejected."""
    opened = create_story(client, "interactive")
    response = client.post(
        f"/stories/{opened['story_id']}/revise",
        json={
            "revision_instruction": "Change it",
            "target": {
                "type": "selection",
                "start_offset": 0,
                "end_offset": 500,
                "selected_text": "Ada saw a shy star.",
            },
        },
    )
    assert response.status_code == 422
    assert response.json()["error"] == "selection_mismatch"


def test_reject_unknown_story(client: TestClient) -> None:
    """Continue and revise both report a story that was never created."""
    missing = "st_missing"
    continued = client.post(
        f"/stories/{missing}/continue",
        json={"selected_choice": "Wave hello"},
    )
    revised = client.post(
        f"/stories/{missing}/revise",
        json={
            "revision_instruction": "Shorter",
            "target": {"type": "whole_story"},
        },
    )
    assert continued.status_code == 404
    assert continued.json()["error"] == "story_not_found"
    assert revised.status_code == 404
    assert revised.json()["error"] == "story_not_found"


def test_reject_invalid_create_body(client: TestClient) -> None:
    """Age, format, and theme are checked before a story is started."""
    base = {
        "prompt": "a shy star",
        "format": "complete",
        "age": 6,
        "theme": "space",
    }
    too_young = client.post("/stories", json={**base, "age": 4})
    bad_format = client.post("/stories", json={**base, "format": "serial"})
    bad_theme = client.post("/stories", json={**base, "theme": "horror"})
    assert too_young.status_code == 422
    assert bad_format.status_code == 422
    assert bad_theme.status_code == 422
