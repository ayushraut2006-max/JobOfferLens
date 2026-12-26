import pytest

from ml import sources
from ml.sources import NO_LABEL, NOT_JOB, NOT_REAL, OTHER_LANGUAGE, Row


def test_jobkavach_keeps_clear_labels_and_marks_real_adverts():
    advert = {"verdict": "legit", "source": "emscad", "message": "Job title: Clerk"}
    template = {"verdict": "scam", "source": "synthetic_india", "message": "Pay Rs 500 to join"}
    assert sources.pick_jobkavach(advert) == Row("Job title: Clerk", 0, "jobkavach", "real", "train")
    assert sources.pick_jobkavach(template) == Row("Pay Rs 500 to join", 1, "jobkavach", "synthetic", "train")
    assert sources.pick_jobkavach({**advert, "verdict": "suspicious"}) == NO_LABEL


def test_naukrishield_takes_only_the_message_out_of_the_prompt():
    record = {"lang": "original", "script": "latn", "verdict": "SCAM", "prompt": "Rules...\nJob offer:\nPay now"}
    assert sources.pick_naukrishield_train(record).text == "Pay now"
    assert sources.pick_naukrishield_train({**record, "script": "deva"}) == OTHER_LANGUAGE
    assert sources.pick_naukrishield_train({**record, "verdict": "VERIFY_FIRST"}) == NO_LABEL


def test_held_out_rows_never_go_into_training():
    held_out = {"lang": "en", "verdict": "LIKELY_GENUINE", "text": "Interview on Monday"}
    assert sources.pick_naukrishield_heldout(held_out).split == "eval_naukrishield"

    real = {"category": "Job_Scam", "is_synthetic": "False", "label": "1", "message_text": "Pay to join"}
    assert sources.pick_indian_social(real).split == "eval_real"
    assert sources.pick_indian_social({**real, "is_synthetic": "True"}).split == "train"

    scam = {"family": "job_task", "label": "scam", "origin": "real", "text": "Like videos and earn"}
    assert sources.pick_scam_shield_eval(scam).split == "eval_real"
    assert sources.pick_scam_shield_train(scam).split == "train"


def test_other_topics_are_left_out():
    bank = {"family": "bank_account", "label": "scam", "origin": "real", "text": "Your account is locked"}
    assert sources.pick_scam_shield_train(bank) == NOT_JOB
    assert sources.pick_indian_social({"category": "Lottery_Scam"}) == NOT_JOB


def test_afriscam_leaves_out_unconfirmed_and_synthetic_rows():
    record = {
        "observation_id": "X",
        "category": "Employment fraud",
        "record_origin": "real_world",
        "fraud_status": "suspected_fraud",
        "message_text_redacted": "Send a fee for your job letter",
    }
    assert sources.pick_afriscam(record).label == 1
    assert sources.pick_afriscam({**record, "fraud_status": "unassessed"}) == NO_LABEL
    assert sources.pick_afriscam({**record, "record_origin": "synthetic"}) == NOT_REAL


def test_a_changed_download_stops_the_run(tmp_path, monkeypatch):
    (tmp_path / "data.jsonl").write_text("{}\n", encoding="utf-8")
    monkeypatch.setattr(sources, "RAW_DIR", tmp_path)
    monkeypatch.setattr(sources, "FILES", [("data.jsonl", "0" * 64, sources.pick_jobkavach)])
    with pytest.raises(ValueError, match="not the file we checked"):
        sources.load_rows()
