"""Train our word model from the training messages and save its numbers for app/model.py.

Run: python -m ml.train_model (needs requirements-data.txt and the files in ml/data/processed/)
"""

import csv
import json
import random
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from app.model import MODEL_FILE, features

DATA = Path(__file__).parent / "data"

# Nearly all genuine rows are adverts or templates from one dataset, and almost none say "your interview" or
# "please call". Without our own ordinary messages the model warned about normal HR messages, so those count
# more. So do the few real scam messages, because most other scam rows were written by a computer.
ORDINARY_WEIGHT = 8
REAL_SCAM_WEIGHT = 4
# Word counts between the length groups. Each group gets the same say for scam and genuine messages, so a
# short message is not suspicious just for being short.
LENGTHS = [12, 20, 30, 45, 70, 150]
MAX_BOOST = 6


def read_lines(path: Path) -> list[str]:
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def message_sized(advert: str, rng: random.Random) -> str:
    """Take 15 to 60 neighbouring words, because people paste messages and not long web pages."""
    words = advert.split()
    size = rng.randint(15, 60)
    if len(words) <= size:
        return advert
    start = rng.randrange(len(words) - size)
    return " ".join(words[start : start + size])


def training_messages(rows: list[dict], ordinary: list[str]) -> tuple[list[str], np.ndarray, np.ndarray]:
    """Return the messages, their labels (1 is a scam) and how much each one counts."""
    rng = random.Random(26)
    texts, labels, weights = [], [], []
    for row in rows:
        text, label, weight = row["text"], int(row["label"]), 1
        if row["source"] == "jobkavach" and row["origin"] == "real":
            # Real job adverts. The scam ones mostly read like normal adverts, so they teach nothing useful.
            if label == 1:
                continue
            text = message_sized(text, rng)
        elif row["source"] == "scam_shield":
            weight = ORDINARY_WEIGHT if label == 0 else 1 if row["origin"] == "written" else REAL_SCAM_WEIGHT
        texts.append(text)
        labels.append(label)
        weights.append(weight)
    texts += ordinary
    labels += [0] * len(ordinary)
    weights += [ORDINARY_WEIGHT] * len(ordinary)

    labels, weights = np.array(labels), np.array(weights, dtype=float)
    group = np.digitize([len(text.split()) for text in texts], LENGTHS)
    for number in set(group):
        parts = [(group == number) & (labels == label) for label in (0, 1)]
        totals = [weights[part].sum() for part in parts]
        for part, total in zip(parts, totals):
            if total:
                weights[part] *= min(MAX_BOOST, sum(totals) / 2 / total)
    return texts, labels, weights


def train(rows: list[dict], ordinary: list[str]) -> dict:
    texts, labels, weights = training_messages(rows, ordinary)
    counter = TfidfVectorizer(analyzer=features, min_df=3, sublinear_tf=True)
    model = LogisticRegression(alpha=0.3, max_iter=3000).fit(counter.fit_transform(texts), labels, sample_weight=weights)
    words = {
        word: [round(float(counter.idf_[place]), 3), round(float(model.coef_[0][place]), 3)]
        for word, place in sorted(counter.vocabulary_.items())
    }
    return {"start": round(float(model.intercept_[0]), 4), "words": words}


def main() -> None:
    with (DATA / "processed" / "train.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    model = train(rows, read_lines(DATA / "ordinary_messages.txt"))
    MODEL_FILE.write_text(json.dumps(model, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"Saved {len(model['words'])} words and word pairs, {MODEL_FILE.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
