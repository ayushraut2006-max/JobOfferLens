import pytest

from app.input_checks import check_input
from app.text import plain


@pytest.mark.parametrize(
    "message",
    [
        "नौकरी के लिए 500 रुपये जमा करें और आज ही जुड़ें",
        "வேலை வாய்ப்பு உள்ளது, இன்று விண்ணப்பிக்கவும்",
        "Job vacancy: आज ही अपना रजिस्ट्रेशन शुल्क जमा करें और नौकरी पाएं",
    ],
)
def test_other_scripts_are_not_checked(message):
    assert check_input(message) == "UNSUPPORTED_LANGUAGE"


def test_a_greeting_in_another_script_does_not_stop_the_check():
    assert check_input("नमस्ते, please pay the joining fee of Rs 500 to confirm your job interview today") is None


@pytest.mark.parametrize("message", ["Hi", "job offer", "a b c d", "👍👍👍👍👍👍👍👍👍👍👍👍"])
def test_very_short_messages(message):
    assert check_input(message) == "TOO_SHORT"


@pytest.mark.parametrize(
    "message",
    [
        "Your parcel is waiting. Pay Rs 25 for delivery here.",
        "Happy birthday! See you at dinner tonight.",
        "Your electricity bill is due tomorrow. Please pay online.",
    ],
)
def test_other_topics(message):
    assert check_input(message) == "NOT_JOB_RELATED"


@pytest.mark.parametrize(
    "message",
    [
        "Your interview is on Tuesday at 11 AM at our office.",
        "Earn Rs 3,000 daily by completing simple tasks on your phone.",
        "Need w0rk fr0m h0me? Easy j0b, message me now.",
        "𝗛𝗶𝗿𝗶𝗻𝗴 now for our Pune office, apply today",
        "Your Canada visa is approved. Pay the processing fee of $300 to the agent.",
        "Your application has passed, you can get 8000RS/ day.",
        "Drive around with our logo on your car and get $300 every week.",
        "Need 5 helpers for our site in Nagpur. Rs 700 per day.",
        "Your work permit is ready, deposit ₹20,000 today to collect it.",
    ],
)
def test_job_messages_go_on_to_the_rules(message):
    assert check_input(message) is None


@pytest.mark.parametrize("message", ["𝗣𝗮𝘆 ₹500 😀 “now”", "Straße İstanbul ﬁne", "W0rk at 10am, Rs 5,000/day, 0f course"])
def test_plain_text_keeps_every_position(message):
    assert len(plain(message)) == len(message)


def test_plain_text_undoes_letter_swaps_but_not_numbers():
    assert plain("H0ME J0B at 10am for Rs 5000") == "home job at 10am for rs 5000"
