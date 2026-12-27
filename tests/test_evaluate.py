import json
import re

import pytest

from app.analyzer import analyze
from ml import evaluate

FEE = "Pay a registration fee of Rs 500 to get this job."
INTERVIEW = "Your interview for the accounts job is on Tuesday at 11 AM in our Pune office."
# Only the text model notices this one.
SOFT_SCAM = (
    "Greetings! Our company offers remote part-time positions. You can earn extra income every day from home. "
    "Contact our manager now to begin."
)


def row(text, label):
    return {"text": text, "label": str(label)}


def test_scores_worked_out_by_hand():
    # 4 scams, 3 of them caught. 5 genuine messages, 1 of them flagged.
    counts = {
        "scam": {"HIGH_RISK": 1, "SUSPICIOUS_VERIFY": 2, "NOT_JOB_RELATED": 1},
        "genuine": {"SUSPICIOUS_VERIFY": 1, "NO_CLEAR_SCAM_SIGNALS": 4},
    }
    scores = evaluate.measure(counts)
    assert [scores[name] for name in ("caught", "missed", "false_alarms", "quiet")] == [3, 1, 1, 4]
    assert (scores["precision"], scores["recall"], scores["f1"]) == (0.75, 0.75, 0.75)
    assert scores["false_alarm_rate"] == 0.2
    high = evaluate.measure(counts, ("HIGH_RISK",))
    assert (high["recall"], high["precision"], high["false_alarms"]) == (0.25, 1, 0)


def test_no_division_by_zero_when_there_is_nothing_to_count():
    scores = evaluate.measure({"scam": {}, "genuine": {"NO_CLEAR_SCAM_SIGNALS": 2}})
    assert (scores["precision"], scores["recall"], scores["false_alarm_rate"]) == (None, None, 0.0)


def test_likely_range_matches_known_values():
    # Newcombe (1998), Table I: 15 of 148 gives 0.0624 to 0.1605, and 0 of 20 gives 0 to 0.1611.
    assert evaluate.likely_range(15, 148) == [0.062, 0.16]
    assert evaluate.likely_range(0, 20) == [0, 0.161]


def test_every_version_counts_every_message_once():
    rows = [row(FEE, 1), row(SOFT_SCAM, 1), row(INTERVIEW, 0), row("See you at dinner tonight, bring the cake.", 0)]
    counts = evaluate.evaluate(rows)
    assert list(counts) == ["rules", "model", "both"]
    for version in counts.values():
        assert sum(version["scam"].values()) == sum(version["genuine"].values()) == 2
        assert version["genuine"]["NOT_JOB_RELATED"] == version["genuine"]["NO_CLEAR_SCAM_SIGNALS"] == 1
    assert (counts["rules"]["scam"]["HIGH_RISK"], counts["rules"]["scam"]["NO_CLEAR_SCAM_SIGNALS"]) == (1, 1)
    assert (counts["both"]["scam"]["HIGH_RISK"], counts["both"]["scam"]["SUSPICIOUS_VERIFY"]) == (1, 1)
    assert counts["model"]["scam"]["HIGH_RISK"] == 0


def test_the_final_test_runs_only_once(monkeypatch, tmp_path):
    results = tmp_path / "results.json"
    results.write_text("{}")
    monkeypatch.setattr(evaluate, "RESULTS", results)
    with pytest.raises(SystemExit, match="already been run"):
        evaluate.main()


def test_a_changed_test_file_is_refused(monkeypatch, tmp_path):
    (tmp_path / "processed").mkdir()
    (tmp_path / "processed" / "eval_real.csv").write_text("text,label,source,origin\n")
    (tmp_path / "manifest.json").write_text(json.dumps({"splits": {"eval_real": {"sha256": "other"}}}))
    monkeypatch.setattr(evaluate, "DATA", tmp_path)
    with pytest.raises(ValueError, match="not the file"):
        evaluate.read_test_set("eval_real")


@pytest.mark.skipif(not evaluate.RESULTS.exists(), reason="The final test has not been run yet.")
def test_nothing_changed_after_the_final_test():
    # If this fails, the rules or the model changed, so the published scores no longer describe the tool.
    results = json.loads(evaluate.RESULTS.read_text(encoding="utf-8"))
    assert results["about"]["fingerprint"] == evaluate.fingerprint()


def test_the_mistakes_we_show_are_real_mistakes_without_contact_details():
    mistakes = json.loads((evaluate.ROOT / "ml" / "mistakes.json").read_text(encoding="utf-8"))
    assert set(mistakes) <= set(evaluate.TEST_SETS)
    for mistake in (mistake for group in mistakes.values() for mistake in group):
        assert mistake["label"] == "scam" and mistake["risk_band"] not in evaluate.WARNINGS
        assert analyze(mistake["text"]).risk_band == mistake["risk_band"]
        assert not re.search(r"\d{7,}|@|https?:|www\.", mistake["text"])
