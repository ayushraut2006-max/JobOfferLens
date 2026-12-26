import logging

import pytest
from fastapi.testclient import TestClient

from app import analyzer
from app.main import app
from app.schemas import AnalysisResult, RedFlag

client = TestClient(app)

MESSAGE = "\U0001f600 Pay Rs 500 to join."


@pytest.fixture
def fake_analyzer(monkeypatch):
    """Stand in for the rules, and record which messages reach them."""
    received = []

    def analyze(message):
        received.append(message)
        start = message.find("Pay Rs 500")
        flags = []
        if start >= 0:
            flags = [RedFlag(code="UPFRONT_FEE", severity="strong", title="It asks for money",
                             evidence="Pay Rs 500", start=start, end=start + 10, explanation="Why")]
        return AnalysisResult(risk_band="HIGH_RISK", red_flags=flags)

    monkeypatch.setattr(analyzer, "analyze", analyze)
    return received


def test_result_has_the_agreed_format(fake_analyzer):
    response = client.post("/api/analyze", json={"message": MESSAGE})
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.json() == {
        "risk_band": "HIGH_RISK",
        "scam_types": [],
        "red_flags": [{
            "code": "UPFRONT_FEE", "severity": "strong", "title": "It asks for money",
            "evidence": "Pay Rs 500", "start": 2, "end": 12, "explanation": "Why",
        }],
        "links": [],
        "uncertainty": [],
        "next_steps": [],
        "ml": {"used": False, "score": None, "raised_band": False},
    }


def test_message_reaches_the_rules_unchanged(fake_analyzer):
    message = "  Two\nlines \U0001f600 "
    client.post("/api/analyze", json={"message": message})
    assert fake_analyzer == [message]


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ({"message": ""}, "paste a message"),
        ({"message": " \n\t "}, "paste a message"),
        ({"message": "x" * 10_001}, "too long"),
        ({"message": 5}, "JSON"),
        ({"text": "hello"}, "JSON"),
        ({}, "JSON"),
    ],
)
def test_bad_input_gets_a_clear_error(fake_analyzer, body, expected):
    response = client.post("/api/analyze", json=body)
    assert response.status_code == 422
    assert expected in response.json()["error"]
    assert fake_analyzer == []


def test_broken_json_gets_a_clear_error():
    response = client.post("/api/analyze", content="{oops", headers={"content-type": "application/json"})
    assert response.status_code == 422
    assert "JSON" in response.json()["error"]


def test_longest_allowed_message_is_accepted(fake_analyzer):
    # Emoji count as one character each, on the page and here.
    assert client.post("/api/analyze", json={"message": "\U0001f600" * 10_000}).status_code == 200


def test_errors_and_logs_never_contain_the_message(fake_analyzer, caplog):
    caplog.set_level(logging.DEBUG)
    good = client.post("/api/analyze", json={"message": "private-words Pay Rs 500"})
    bad = client.post("/api/analyze", json={"message": "private-words" * 1000})
    assert (good.status_code, bad.status_code) == (200, 422)
    assert "private-words" not in bad.text
    assert "private-words" not in caplog.text


def test_the_real_rules_answer_through_the_api():
    result = client.post("/api/analyze", json={"message": "\U0001f600 Pay the joining fee of Rs 500 for this job."}).json()
    flag = result["red_flags"][0]
    assert (result["risk_band"], result["scam_types"]) == ("HIGH_RISK", ["upfront_fee"])
    assert (flag["evidence"], flag["start"], flag["end"]) == ("Pay the joining fee of Rs 500", 2, 31)
