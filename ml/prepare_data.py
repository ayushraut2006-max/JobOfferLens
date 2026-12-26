"""Build the training, development and evaluation files, and a manifest that describes them.

Run from the project folder: python -m ml.prepare_data
The message files stay on this computer. Only the manifest goes into Git, so any change in the data shows up there.
"""

import csv
import hashlib
import io
import json
import random
from collections import Counter

from ml.duplicates import NEAR_COPY, NearCopies, exact_key
from ml.english import why_not_english
from ml.sources import DATASETS, FILES, RAW_DIR, Row, load_rows, read_records

DATA_DIR = RAW_DIR.parent
DEV_SHARE = 0.3

AI_INSTRUCTION = "instruction to an AI, not a message"
EXACT_COPY = "exact copy of an earlier row"
COPY_OF_EVAL = "near-copy of an evaluation row"
COPY_OF_DEV = "near-copy of a development row"


def is_ai_instruction(text: str) -> bool:
    """Some NaukriShield rows are prompts that ask an AI to write a JSON verdict."""
    text = text.casefold()
    return "naukrishield" in text or ("json" in text and "verdict" in text)


def split_near_copies(rows: list[Row], others: list[Row]) -> tuple[list[Row], list[Row]]:
    """Return the rows that are not near-copies of the others, then the rows that are."""
    copies = NearCopies([row.text for row in others])
    kept, removed = [], []
    for row in rows:
        (removed if copies.of(row.text) else kept).append(row)
    return kept, removed


def near_copy_groups(rows: list[Row]) -> list[list[Row]]:
    """Put rows that are near-copies of each other, directly or through another row, into one group."""
    copies = NearCopies([row.text for row in rows])
    groups, seen = [], set()
    for start in range(len(rows)):
        if start in seen:
            continue
        seen.add(start)
        waiting, group = [start], []
        while waiting:
            number = waiting.pop()
            group.append(rows[number])
            new = copies.of(rows[number].text).keys() - seen
            seen |= new
            waiting += sorted(new)
        groups.append(group)
    return groups


def choose_dev(train: list[Row]) -> list[Row]:
    """Set aside about 30% of the real scam messages, never splitting a group of near-copies.

    The real job adverts in JobKavach are not used here: they are long web pages, not messages.
    """
    real_scams = [row for row in train if row.source == "scam_shield" and row.origin == "real" and row.label == 1]
    groups = near_copy_groups(real_scams)
    random.Random(26).shuffle(groups)
    target, dev = round(DEV_SHARE * len(real_scams)), []
    for group in groups:
        if len(dev) + len(group) <= target:
            dev += group
    return dev


def build(rows: list[Row]) -> tuple[dict[str, list[Row]], dict[str, Counter]]:
    """Return the rows of each split, and how many rows of each source were removed for each reason."""
    removed: dict[str, Counter] = {}

    def remove(reason: str, row: Row) -> None:
        removed.setdefault(reason, Counter())[row.source] += 1

    clean, seen = [], set()
    # Evaluation rows go first, so a copy is removed from training and not from the test.
    for row in sorted(rows, key=lambda row: row.split == "train"):
        reason = AI_INSTRUCTION if is_ai_instruction(row.text) else why_not_english(row.text)
        if reason is None and exact_key(row.text) in seen:
            reason = EXACT_COPY
        if reason:
            remove(reason, row)
        else:
            seen.add(exact_key(row.text))
            clean.append(row)

    splits = {name: [row for row in clean if row.split == name] for name in ("eval_real", "eval_naukrishield")}
    train = [row for row in clean if row.split == "train"]

    train, copies = split_near_copies(train, splits["eval_real"] + splits["eval_naukrishield"])
    for row in copies:
        remove(COPY_OF_EVAL, row)

    dev = choose_dev(train)
    chosen = set(dev)
    train, copies = split_near_copies([row for row in train if row not in chosen], dev)
    for row in copies:
        remove(COPY_OF_DEV, row)

    return {"train": train, "dev": dev, **splits}, removed


def to_csv(rows: list[Row]) -> bytes:
    file = io.StringIO()
    writer = csv.writer(file, lineterminator="\n")
    writer.writerow(["text", "label", "source", "origin"])
    writer.writerows([row.text, row.label, row.source, row.origin] for row in rows)
    return file.getvalue().encode("utf-8")


def main() -> None:
    rows, left_out = load_rows()
    splits, removed = build(rows)

    held_out = splits["dev"] + splits["eval_real"] + splits["eval_naukrishield"]
    if split_near_copies(splits["train"], held_out)[1]:
        raise AssertionError("A training row is still a near-copy of a held-out row.")

    out_dir = DATA_DIR / "processed"
    out_dir.mkdir(exist_ok=True)
    manifest = {
        "near_copy_threshold": NEAR_COPY,
        "sources": {
            key: {
                **details,
                "files": {
                    name: {
                        "sha256": sha256,
                        "records": len(read_records(RAW_DIR / name)),
                        "left_out": dict(sorted(left_out[name].items())),
                    }
                    for name, sha256, _ in FILES
                    if name.startswith(f"{key}/")
                },
            }
            for key, details in DATASETS.items()
        },
        "removed": {reason: dict(sorted(counts.items())) for reason, counts in sorted(removed.items())},
        "splits": {},
    }
    for name, split_rows in splits.items():
        content = to_csv(split_rows)
        (out_dir / f"{name}.csv").write_bytes(content)
        by_source = Counter((row.source, row.origin, "scam" if row.label else "genuine") for row in split_rows)
        manifest["splits"][name] = {
            "rows": len(split_rows),
            "scam": sum(row.label for row in split_rows),
            "genuine": sum(1 - row.label for row in split_rows),
            "by_source": {" / ".join(key): count for key, count in sorted(by_source.items())},
            "sha256": hashlib.sha256(content).hexdigest(),
        }
    text = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    (DATA_DIR / "manifest.json").write_text(text, encoding="utf-8", newline="\n")
    print(json.dumps({"removed": manifest["removed"], "splits": manifest["splits"]}, indent=2))


if __name__ == "__main__":
    main()
