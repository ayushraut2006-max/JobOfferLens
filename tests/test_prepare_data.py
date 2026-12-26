import pytest

from ml import prepare_data
from ml.sources import Row

SCAM = "Dear candidate, pay Rs {} as a training kit fee today to confirm your seat at our office"


def row(text, split="train", label=1, source="scam_shield", origin="real"):
    return Row(text, label, source, origin, split)


@pytest.fixture(autouse=True)
def every_message_is_english(monkeypatch):
    # The language detector has its own tests and needs an extra package.
    monkeypatch.setattr(prepare_data, "why_not_english", lambda text: None)


def test_copies_of_test_messages_leave_training_and_stay_in_the_test():
    rows = [
        row(SCAM.format(500)),
        row(SCAM.format(900), split="eval_real"),
        row("Your interview is on Tuesday at 11 AM. Please bring your resume.", label=0),
        row("YOUR INTERVIEW is on Tuesday at 11 AM.  Please bring your resume.", label=0),
    ]
    splits, removed = prepare_data.build(rows)
    assert [item.text for item in splits["eval_real"]] == [SCAM.format(900)]
    assert [item.text for item in splits["train"]] == [rows[2].text]
    assert removed[prepare_data.COPY_OF_EVAL]["scam_shield"] == 1
    assert removed[prepare_data.EXACT_COPY]["scam_shield"] == 1


def test_prompts_written_for_an_ai_are_removed():
    assert prepare_data.is_ai_instruction("Act as NaukriShield and check the offer below")
    assert prepare_data.is_ai_instruction("Return JSON with a verdict and a reason")
    assert not prepare_data.is_ai_instruction("We need a developer who knows JSON and Python")


def different_messages(count):
    return [row(f"offer{n} alpha{n} pays{n} daily{n} after{n} your{n} deposit{n}") for n in range(count)]


def test_development_set_is_about_30_percent_and_keeps_near_copies_together():
    family = [row(SCAM.format("") + f" ref{n}") for n in range(4)]
    train = different_messages(16) + family
    dev = prepare_data.choose_dev(train)
    assert 1 <= len(dev) <= 6
    assert len(set(family) & set(dev)) in (0, len(family))
    assert dev == prepare_data.choose_dev(train), "the same data must give the same split"


def test_development_set_uses_only_real_scam_messages():
    others = [
        *(item._replace(origin="written") for item in different_messages(5)),
        *(item._replace(source="jobkavach") for item in different_messages(5)),
        *(item._replace(label=0) for item in different_messages(5)),
    ]
    assert prepare_data.choose_dev(others) == []


def test_messages_with_commas_quotes_and_line_breaks_survive_saving():
    text = 'Dear "candidate",\npay Rs 1,500 now'
    assert prepare_data.to_csv([row(text)]).decode() == (
        'text,label,source,origin\n"Dear ""candidate"",\npay Rs 1,500 now",1,scam_shield,real\n'
    )
