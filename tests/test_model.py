import math
from pathlib import Path

import pytest

from app import model
from app.analyzer import MODEL_LIMIT, analyze

TESTS = Path(__file__).parent
ORDINARY = "Your interview for the accounts job is on Tuesday at 11 AM in our Pune office."
SCAM = "Pay a registration fee of Rs 500 to get this job."
# No rule notices this one.
SOFT_SCAM = (
    "Greetings! Our company offers remote part-time positions. You can earn extra income every day from home. "
    "Contact our manager now to begin."
)


def read_lines(name):
    return [line for line in (TESTS / name).read_text(encoding="utf-8").splitlines() if line.strip()]


def test_the_score_is_the_usual_tf_idf_sum(monkeypatch):
    monkeypatch.setattr(model, "MODEL", {"start": -1, "words": {"fee": [2, 3], "visit": [1, -2]}})
    fee, visit = (1 + math.log(2)) * 2, 1
    total = (fee * 3 + visit * -2) / math.hypot(fee, visit)
    assert model.score("Fee, fee, visit!") == pytest.approx(1 / (1 + math.exp(1 - total)))
    assert model.score("Nothing known here") is None


def test_links_numbers_and_dataset_tags_do_not_change_the_score():
    message = "Apply for this job {} and call {} about the salary of {} per day"
    plain = model.score(message.format("", "", ""))
    assert model.score(message.format("https://jobs.example/a", "+91 98765 43210", "Rs. 5,000")) == plain
    assert model.score(message.format("<URL>", "<PHONE_NUMBER>", "10000rs")) == plain
    assert model.score(message.format("[link]", "hr@jobs.example", "₹500/-")) == plain


def test_the_model_can_raise_a_message_that_the_rules_miss():
    result = analyze(SOFT_SCAM)
    assert (result.risk_band, result.red_flags) == ("SUSPICIOUS_VERIFY", [])
    assert result.ml.used and result.ml.raised_band and result.ml.score >= MODEL_LIMIT
    assert any("text model" in line for line in result.uncertainty)


@pytest.mark.parametrize("message", [SCAM, "Message our HR on Telegram only for this data entry job.", ORDINARY])
def test_a_low_score_never_lowers_a_warning(message, monkeypatch):
    monkeypatch.setattr(model, "score", lambda message: None)
    rules_only = analyze(message)
    monkeypatch.setattr(model, "score", lambda message: 0.0)
    assert analyze(message).risk_band == rules_only.risk_band


@pytest.mark.parametrize(
    ("message", "band"),
    [
        (SCAM, "HIGH_RISK"),
        (ORDINARY, "SUSPICIOUS_VERIFY"),
        ("The weather in Goa is lovely this week, let us plan a trip.", "NOT_JOB_RELATED"),
        ("Hi", "TOO_SHORT"),
    ],
)
def test_the_highest_score_only_moves_a_clear_job_message_to_verify_first(message, band, monkeypatch):
    monkeypatch.setattr(model, "score", lambda message: 1.0)
    result = analyze(message)
    assert result.risk_band == band
    assert result.ml.raised_band == (message == ORDINARY)


@pytest.mark.parametrize("content", [None, "not json"])
def test_the_rules_still_work_when_the_model_file_is_missing_or_broken(content, monkeypatch, tmp_path):
    file = tmp_path / "model.json"
    if content:
        file.write_text(content)
    monkeypatch.setattr(model, "MODEL_FILE", file)
    monkeypatch.setattr(model, "MODEL", model.load())
    result = analyze(SCAM)
    assert result.risk_band == "HIGH_RISK"
    assert not result.ml.used and result.ml.score is None


# None of these is used for training. An AI helper that had not seen our rules, tests or model wrote the last file.
@pytest.mark.parametrize("name", ["genuine_messages.txt", "small_business_messages.txt", "unseen_ordinary_messages.txt"])
def test_the_model_does_not_raise_ordinary_messages(name):
    assert [line for line in read_lines(name) if analyze(line).ml.raised_band] == []


def test_no_test_message_is_used_for_training():
    training = (TESTS.parent / "ml" / "data" / "ordinary_messages.txt").read_text(encoding="utf-8")
    for name in ("genuine_messages.txt", "small_business_messages.txt", "unseen_ordinary_messages.txt"):
        assert [line for line in read_lines(name) if line in training] == []
