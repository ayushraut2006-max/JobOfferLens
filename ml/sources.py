"""Read the public datasets and pick out their job messages.

The original downloads live in ml/data/raw/, which is not in Git. ml/data/README.md says where to get them.
"""

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import NamedTuple

RAW_DIR = Path(__file__).parent / "data" / "raw"

NOT_JOB = "not a job message"
NO_LABEL = "no clear scam or genuine label"
OTHER_LANGUAGE = "marked as not English by the dataset"
NOT_REAL = "synthetic, so not used as a real test message"


DATASETS = {
    "jobkavach": {
        "title": "JobKavach: India Job and Task Scam Dataset",
        "creator": "J Srujan Vishwakarma",
        "licence": "CC BY 4.0",
        "url": "https://www.kaggle.com/datasets/jsrujanvishwakarma/jobkavach-india-job-scams",
    },
    "naukrishield": {
        "title": "NaukriShield Job Offers",
        "creator": "Adhipatya Saxena",
        "licence": "CC BY-SA 4.0",
        "url": "https://www.kaggle.com/datasets/adhipatyasaxena/naukrishield-job-offers",
    },
    "indian_social": {
        "title": "Indian Social Media Fraud & Scam Detection Dataset",
        "creator": "Nikhil Chauhan",
        "licence": "CC BY 4.0",
        "url": "https://www.kaggle.com/datasets/nikhilchauhan02/indian-social-media-fraud-and-scam-detection-dataset",
    },
    "scam_shield": {
        "title": "Scam Shield",
        "creator": "Mohamed Rasheq and the original authors listed on its page",
        "licence": "CC BY 4.0",
        "url": "https://huggingface.co/datasets/rasheq/scam-shield-sms",
    },
    "afriscam": {
        "title": "AfriScam",
        "creator": "Tosin Amuda and Chanice Wanjiku Irungu",
        "licence": "CC BY 4.0",
        "url": "https://huggingface.co/datasets/Afrieval/AfriScam",
    },
}


class Row(NamedTuple):
    text: str
    label: int  # 1 is a scam, 0 is not
    source: str
    origin: str  # real, synthetic, written, translated or not stated
    split: str  # train, eval_real or eval_naukrishield


# Each function below returns a Row to keep, or the reason the raw record is left out.


def pick_jobkavach(record: dict) -> Row | str:
    if record["verdict"] == "suspicious":
        return NO_LABEL
    # The EMSCAD part is real job adverts. The rest comes from templates.
    origin = "real" if record["source"] == "emscad" else "synthetic"
    return Row(record["message"], int(record["verdict"] == "scam"), "jobkavach", origin, "train")


def pick_naukrishield_train(record: dict) -> Row | str:
    if record["lang"] != "original" or record["script"] != "latn":
        return OTHER_LANGUAGE
    if record["verdict"] == "VERIFY_FIRST":
        return NO_LABEL
    message = record["prompt"].split("Job offer:\n", 1)[1]
    return Row(message, int(record["verdict"] == "SCAM"), "naukrishield", "not stated", "train")


def pick_naukrishield_heldout(record: dict) -> Row | str:
    if record["lang"] != "en":
        return OTHER_LANGUAGE
    if record["verdict"] == "VERIFY_FIRST":
        return NO_LABEL
    return Row(record["text"], int(record["verdict"] == "SCAM"), "naukrishield", "not stated", "eval_naukrishield")


def pick_indian_social(record: dict) -> Row | str:
    if not record["category"].startswith("Job_"):
        return NOT_JOB
    synthetic = record["is_synthetic"] == "True"
    return Row(
        record["message_text"],
        int(record["label"]),
        "indian_social",
        "synthetic" if synthetic else "real",
        "train" if synthetic else "eval_real",
    )


def pick_scam_shield(record: dict, split: str) -> Row | str:
    # The last two families are genuine. Without them every row from this source would be a scam.
    if record["family"] not in {"job_task", "recruiter_real", "job_platform"}:
        return NOT_JOB
    if record["label"] == "spam":
        return NO_LABEL
    return Row(record["text"], int(record["label"] == "scam"), "scam_shield", record["origin"], split)


def pick_scam_shield_train(record: dict) -> Row | str:
    return pick_scam_shield(record, "train")


def pick_scam_shield_eval(record: dict) -> Row | str:
    return pick_scam_shield(record, "eval_real")


def pick_afriscam(record: dict) -> Row | str:
    # Genuine records have no category. This is the only genuine one about recruitment.
    genuine_job = record["observation_id"] == "AF-SCAM-NG-REAL-0034"
    if record["category"] != "Employment fraud" and not genuine_job:
        return NOT_JOB
    if record["record_origin"] != "real_world":
        return NOT_REAL
    if record["fraud_status"] == "unassessed":
        return NO_LABEL
    return Row(record["message_text_redacted"], int(not genuine_job), "afriscam", "real", "eval_real")


# File, SHA-256 of the download we checked, and how to read it.
FILES = [
    (
        "jobkavach/train_raw.jsonl",
        "291a461fa7e27614b5d851fad89d98db214cb68202fd21c204411453013fdd2a",
        pick_jobkavach,
    ),
    (
        "naukrishield/train_clean.jsonl",
        "d93ccb31aa0f474e5249d113d2014a93753345cb7d34a28e79d1438dafd3f6af",
        pick_naukrishield_train,
    ),
    (
        "naukrishield/heldout.jsonl",
        "fd23105dccf2ec05cb046a9dd52923a385aaedb470aa90f965c0a2c1b840aeb2",
        pick_naukrishield_heldout,
    ),
    (
        "indian_social/india_fraud_detection_FINAL.csv",
        "6ceee60c412ff5856e8d9247713f95cd8d0f4dcbd943899d180232d62e900833",
        pick_indian_social,
    ),
    (
        "scam_shield/train.csv",
        "d4e2600013d8d42539c31329484891d4c598fb4c5c2e648bfa7a7402d9240250",
        pick_scam_shield_train,
    ),
    (
        "scam_shield/val.csv",
        "87aa542c8bc1f487788c75821c18c2ca13c5751c5906e2891772d0d1b45c4af9",
        pick_scam_shield_eval,
    ),
    (
        "scam_shield/test.csv",
        "6cd0f4c8720e75f48ca3abbccd03237d33d9490665838c4dc8b6b81aafabd903",
        pick_scam_shield_eval,
    ),
    (
        "afriscam/afriscam-v0.1.jsonl",
        "f6e82cf2485314acb7113cc07915ada69957b97c14d0d33cfd739abf805aead8",
        pick_afriscam,
    ),
]


def read_records(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as file:
        if path.suffix == ".csv":
            return list(csv.DictReader(file))
        return [json.loads(line) for line in file if line.strip()]


def load_rows() -> tuple[list[Row], dict[str, Counter]]:
    """Return every job message we may use, and the count of records left out of each file."""
    rows: list[Row] = []
    left_out: dict[str, Counter] = {}
    for name, sha256, pick in FILES:
        path = RAW_DIR / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != sha256:
            raise ValueError(f"{name} is not the file we checked. Look at what changed before using it.")
        picked = [pick(record) for record in read_records(path)]
        rows += [item for item in picked if isinstance(item, Row)]
        left_out[name] = Counter(item for item in picked if isinstance(item, str))
    return rows, left_out
