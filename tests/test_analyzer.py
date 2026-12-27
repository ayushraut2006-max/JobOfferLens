import re
from pathlib import Path

import pytest

from app.analyzer import NEXT_STEPS, analyze
from app.links import LINK_CODES
from app.rules import RULES

SCAM_TYPES = {
    "upfront_fee", "task_scam", "identity_theft", "money_mule", "government_job", "overseas_job", "recruiter_impersonation",
}
GENUINE = Path(__file__).with_name("genuine_messages.txt")
SMALL_BUSINESS = Path(__file__).with_name("small_business_messages.txt")
SCAM_REQUESTS = Path(__file__).with_name("scam_requests.txt")
SAMPLES = Path(__file__).parents[1] / "app" / "static" / "samples.js"


@pytest.mark.parametrize(
    ("message", "band", "types"),
    [
        ("Pay the ₹500 registration fee to confirm your job.", "HIGH_RISK", ["upfront_fee"]),
        ("Recharge ₹2,000 to continue with today's tasks and earn more.", "HIGH_RISK", ["task_scam"]),
        ("HR team: share the OTP sent to your phone to confirm the job.", "HIGH_RISK", ["identity_theft"]),
        ("Remote job: receive client cheques, deposit them and send us the rest.", "HIGH_RISK", ["money_mule"]),
        ("Railway job: pay ₹50,000 to our agent today.", "HIGH_RISK", ["government_job"]),
        ("Your visa is approved. Pay the visa fee of ₹60,000 to our agent.", "HIGH_RISK", ["overseas_job"]),
        ("I am the HR manager. Send your resume to hr.jobs@gmail.com", "SUSPICIOUS_VERIFY", ["recruiter_impersonation"]),
        ("Limited seats for this job.", "SUSPICIOUS_VERIFY", []),
        ("You are selected for a part time job, contact on WhatsApp now.", "HIGH_RISK", []),
        ("Work from home, wages 5700 Rs a day, all you need is a phone.", "HIGH_RISK", []),
        ("You are selected for a part time job.", "SUSPICIOUS_VERIFY", []),
        ("Your interview is on Tuesday at 11 AM at our office.", "NO_CLEAR_SCAM_SIGNALS", []),
        ("Your parcel is waiting at the post counter.", "NOT_JOB_RELATED", []),
        ("नौकरी के लिए 500 रुपये जमा करें और आज ही जुड़ें", "UNSUPPORTED_LANGUAGE", []),
        ("Hi there", "TOO_SHORT", []),
    ],
)
def test_bands_and_scam_types(message, band, types):
    result = analyze(message)
    assert (result.risk_band, result.scam_types) == (band, types)
    assert result.uncertainty and result.next_steps
    assert all(message[flag.start : flag.end] == flag.evidence for flag in result.red_flags)


def test_samples_on_the_page_give_the_expected_band():
    samples = re.findall(r'name: "([^"]+)",\s+text: "([^"]+)"', SAMPLES.read_text(encoding="utf-8"))
    assert {name: analyze(text).risk_band for name, text in samples} == {
        "Upfront fee": "HIGH_RISK",
        "Paid tasks": "HIGH_RISK",
        "OTP request": "HIGH_RISK",
        "Chat-only recruiter": "SUSPICIOUS_VERIFY",
        "Ordinary interview": "NO_CLEAR_SCAM_SIGNALS",
    }


def test_ordinary_recruiter_messages_get_no_warning():
    # Written for this project, not taken from a dataset.
    messages = GENUINE.read_text(encoding="utf-8").splitlines()
    assert len(messages) > 20
    assert [text for text in messages if analyze(text).risk_band != "NO_CLEAR_SCAM_SIGNALS"] == []


def test_many_ways_of_asking_are_found():
    # Simulated and AI-assisted, one "CODE|message" per line. They guard the rules and are not a measure of accuracy.
    lines = SCAM_REQUESTS.read_text(encoding="utf-8").splitlines()
    assert len(lines) > 100
    missed = []
    for line in lines:
        code, message = line.split("|", 1)
        if code not in {flag.code for flag in analyze(message).red_flags}:
            missed.append(line)
    assert missed == []


def test_a_code_with_a_warning_is_not_a_request():
    for message in [
        "Your OTP for the job portal is 482913. Do not share it with anyone.",
        "The job portal sends an OTP. We will never ask you to tell it to us.",
    ]:
        assert analyze(message).risk_band == "NO_CLEAR_SCAM_SIGNALS"


def test_small_business_hiring_is_never_high_risk():
    # Written for this project. WhatsApp, Gmail and daily pay are normal here, so "verify first" is the most we say.
    messages = SMALL_BUSINESS.read_text(encoding="utf-8").splitlines()
    assert len(messages) > 10
    assert [text for text in messages if analyze(text).risk_band == "HIGH_RISK"] == []


def test_high_risk_from_weak_signs_says_so():
    result = analyze("You are selected for a part time job, contact on WhatsApp now.")
    assert {flag.severity for flag in result.red_flags} == {"weak"}
    assert any("several appear together" in line for line in result.uncertainty)


def test_every_rule_has_a_known_scam_type_and_a_next_step():
    assert {rule.scam_type for rule in RULES} - {None} <= SCAM_TYPES
    assert {rule.code for rule in RULES} | LINK_CODES == set().union(*(codes for codes, _ in NEXT_STEPS))


def test_no_message_is_called_safe():
    for message in ["Your interview is on Tuesday at 11 AM at our office.", "Limited seats for this job.", "Hi there"]:
        text = analyze(message).model_dump_json().lower()
        assert not re.search(r"\b(?:safe|legitimate|genuine|verified)\b", text)


@pytest.mark.parametrize(
    ("message", "code"),
    [
        ("Pay Rs 500, we will refund it later", "PAY_FIRST"),
        ("Share the OTP you just received", "SECRET_CODE"),
        ("Send clear photos of your Aadhaar and PAN card before we tell you the company name", "ID_BEFORE_COMPANY"),
    ],
)
def test_a_strong_sign_without_a_job_word_gives_verify_first(message, code):
    result = analyze(message)
    assert result.risk_band == "SUSPICIOUS_VERIFY"
    assert code in {flag.code for flag in result.red_flags}
    assert any("does not mention a job" in line for line in result.uncertainty)
    assert any("if it came with a job offer" in line for line in result.next_steps)
    # The same words in a job message are still high risk.
    assert analyze(f"{message}. This is for the job.").risk_band == "HIGH_RISK"


@pytest.mark.parametrize(
    "message",
    [
        "Pay the school fees of Rs 5,000 before Friday.",
        "Hi, transfer Rs 2000 for the gas cylinder please.",
        "Your parcel is held. Pay Rs 49 to release it.",
        "You have won a lottery. Pay Rs 999 processing fee to claim it.",
        "Your OTP is 482913. Do not share it with anyone.",
        "Let us meet for dinner tomorrow at 8.",
    ],
)
def test_other_everyday_messages_are_still_not_job_messages(message):
    result = analyze(message)
    assert (result.risk_band, result.red_flags) == ("NOT_JOB_RELATED", [])
