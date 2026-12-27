"""Our own 30 simulated messages. Their expected results were fixed before the first run."""

import json
from pathlib import Path

import pytest

from app.analyzer import analyze

MESSAGES = json.loads(Path(__file__).with_name("simulated_messages.json").read_text(encoding="utf-8"))["messages"]

# What the first run got wrong. When a rule change fixes one, its test fails until the line is removed.
KNOWN_GAPS: dict[str, str] = {}


def with_known_gaps(message):
    gap = KNOWN_GAPS.get(message["id"])
    marks = [pytest.mark.xfail(reason=gap, strict=True, raises=AssertionError)] if gap else []
    return pytest.param(message, id=message["id"], marks=marks)


@pytest.mark.parametrize("message", [with_known_gaps(message) for message in MESSAGES])
def test_simulated_message(message):
    text = message["text"]
    result = analyze(text)

    assert result.risk_band == message["expect"]
    if "type" in message:
        assert message["type"] in result.scam_types
    if "mark" in message:
        start = text.index(message["mark"])
        end = start + len(message["mark"])
        assert any(flag.start < end and flag.end > start for flag in result.red_flags)


def test_there_are_30_messages_and_every_gap_names_one():
    ids = {message["id"] for message in MESSAGES}
    assert len(MESSAGES) == len(ids) == 30
    assert KNOWN_GAPS.keys() <= ids
