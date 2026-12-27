"""The scores part of the Evidence page. The numbers here are made up to test the page and are not results."""

import copy
import json

import pytest

from ml import evidence_page, evidence_scores
from ml.evaluate import measure

SPLITS = {"eval_real": {"rows": 14, "scam": 10, "genuine": 4}, "eval_naukrishield": {"rows": 5, "scam": 3, "genuine": 2}}


def bands(high, verify, clear, other=0):
    return {"HIGH_RISK": high, "SUSPICIOUS_VERIFY": verify, "NO_CLEAR_SCAM_SIGNALS": clear, "NOT_JOB_RELATED": other}


RESULTS = {
    "about": {"date": "2026-01-01", "fingerprint": "made-up"},
    "eval_real": {
        "both": {"scam": bands(5, 3, 1, 1), "genuine": bands(0, 1, 3)},
        "rules": {"scam": bands(5, 1, 3, 1), "genuine": bands(0, 0, 4)},
        "model": {"scam": bands(0, 6, 4), "genuine": bands(0, 1, 3)},
    },
    "eval_naukrishield": {
        "both": {"scam": bands(2, 0, 1), "genuine": bands(0, 0, 2)},
        "rules": {"scam": bands(2, 0, 1), "genuine": bands(0, 0, 2)},
        "model": {"scam": bands(0, 1, 2), "genuine": bands(0, 0, 2)},
    },
}

MISTAKES = {
    "eval_real": [
        {"label": "scam", "risk_band": "NO_CLEAR_SCAM_SIGNALS", "text": "Join <b>today</b>", "reason": "No sign we know."},
    ],
}


def test_without_a_results_file_there_are_no_scores():
    assert "Not measured yet" in evidence_scores.build(None, {}, SPLITS)


def test_caught_scams_and_false_warnings_are_side_by_side():
    page = evidence_scores.build(RESULTS, MISTAKES, SPLITS)
    assert "<strong>8 of 10</strong> scams got a warning (80%, likely range 49% to 94%). 5 of them got High risk." in page
    assert "<strong>1 of 4</strong> genuine messages got a warning they should not have" in page
    assert '<th scope="row">Rules only</th><td>6 of 10</td><td>0 of 4</td>' in page
    assert '<th scope="row">Not a job message</th><td>1</td><td>0</td>' in page
    assert "accura" not in page.lower()


def test_rates_match_a_calculation_by_hand():
    # Any warning, whole tool: 8 of 10 scams (80%), 8 of 9 warnings (89%), F1 16 / 19 (84%), 1 of 4 genuine (25%).
    rates = evidence_scores.rates(RESULTS["eval_real"])
    assert "Any warning<small>The tool: rules and text model</small></th><td>80%</td><td>89%</td><td>84%</td><td>25%</td>" in rates
    assert "High risk only<small>The tool: rules and text model</small></th><td>50%</td><td>100%</td><td>67%</td><td>0%</td>" in rates


def test_the_second_test_is_not_under_real_messages():
    first, second = evidence_scores.build(RESULTS, MISTAKES, SPLITS).split("A second, separate test")
    assert "Scores on real messages" in first and "2 of 3" not in first
    assert "2 of 3" in second and "does not say if they are real" in second


def test_each_mistake_says_how_it_was_found_and_why():
    page = evidence_scores.build(RESULTS, MISTAKES, SPLITS)
    # 2 missed scams and 1 false warning.
    assert "These are 1 of the 3." in page
    assert "<b>Dataset says:</b> scam. <b>Our tool said:</b> No clear scam signals." in page
    assert "<b>Why:</b> No sign we know." in page


def test_quoted_messages_cannot_add_html():
    assert "Join &lt;b&gt;today&lt;/b&gt;" in evidence_scores.build(RESULTS, MISTAKES, SPLITS)


@pytest.mark.parametrize("text", ["Mail hr.jobs@example.com now", "Call +91 98765 43210", "Call 9876543210"])
def test_contact_details_stop_the_build(text):
    mistakes = copy.deepcopy(MISTAKES)
    mistakes["eval_real"][0]["text"] = text
    with pytest.raises(ValueError, match="remove the email address or phone number"):
        evidence_scores.build(RESULTS, mistakes, SPLITS)


def test_the_page_works_before_the_mistakes_are_ready():
    page = evidence_scores.build(RESULTS, {}, SPLITS)
    assert "<strong>8 of 10</strong>" in page and "messages it got wrong" not in page


def test_the_about_part_is_not_a_test_set():
    page = evidence_scores.build(RESULTS, MISTAKES, SPLITS)
    assert page.count('<section class="scores">') == 2 and "made-up" not in page


def test_counts_must_add_up_to_the_set():
    results = copy.deepcopy(RESULTS)
    results["eval_real"]["rules"]["scam"]["HIGH_RISK"] += 1
    with pytest.raises(ValueError, match="11 scam messages, but the set has 10"):
        evidence_scores.build(results, {}, SPLITS)


def test_the_page_shows_scores_only_when_they_exist():
    page = evidence_page.PAGE.read_text(encoding="utf-8")
    assert ("Not measured yet" in page) != evidence_page.RESULTS.exists()
    if evidence_page.RESULTS.exists():
        scores = measure(json.loads(evidence_page.RESULTS.read_text(encoding="utf-8"))["eval_real"]["both"])
        assert f"<strong>{scores['caught']} of {scores['caught'] + scores['missed']}</strong> scams got a warning" in page
