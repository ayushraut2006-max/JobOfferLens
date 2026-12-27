"""Our own 30 simulated messages. Their expected results were fixed before the first run."""

import json
from pathlib import Path

import pytest

from app.analyzer import analyze

MESSAGES = json.loads(Path(__file__).with_name("simulated_messages.json").read_text(encoding="utf-8"))["messages"]

# What the first run got wrong. When a rule change fixes one, its test fails until the line is removed.
KNOWN_GAPS = {
    "id-photos": "Asking for Aadhaar and PAN photos before naming the company gives only SUSPICIOUS_VERIFY.",
    "travel-refund": "A refund the employer pays to the candidate is marked as a fee.",
    "sudden-selection": "'Your job is confirmed' to a stranger is not noticed.",
    "selected-and-letter-link": "The band is right, but 'Open this link' is not part of the marked words.",
    "vague-and-easy-pay": "'Make 4,000 rupees a day' is not noticed, so the band is too low.",
}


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
