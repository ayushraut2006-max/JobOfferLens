"""The final test: score the finished rules and text model on messages they were never built from.

Run once, when nothing will change any more: python -m ml.evaluate
It saves how many messages got each risk band in ml/results.json, never the messages themselves.
"""

import csv
import hashlib
import io
import json
import math
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from typing import get_args
from unittest.mock import patch

from app import model
from app.analyzer import MODEL_LIMIT, analyze
from app.input_checks import check_input
from app.schemas import RiskBand

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "ml" / "data"
RESULTS = ROOT / "ml" / "results.json"
TEST_SETS = ("eval_real", "eval_naukrishield")
# Everything that decides a result. If one of these changes, the saved scores no longer describe the tool.
DECIDES = ("analyzer.py", "context.py", "input_checks.py", "links.py", "model.json", "model.py", "rules.py", "text.py")
WARNINGS = ("HIGH_RISK", "SUSPICIOUS_VERIFY")


def fingerprint() -> str:
    """One hash for the rules and the model. Windows line endings do not change it."""
    content = b"".join((ROOT / "app" / name).read_bytes().replace(b"\r\n", b"\n") for name in DECIDES)
    return hashlib.sha256(content).hexdigest()


def read_test_set(name: str) -> list[dict]:
    content = (DATA / "processed" / f"{name}.csv").read_bytes()
    expected = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))["splits"][name]["sha256"]
    if hashlib.sha256(content).hexdigest() != expected:
        raise ValueError(f"{name}.csv is not the file that the manifest describes.")
    return list(csv.DictReader(io.StringIO(content.decode("utf-8"), newline="")))


def likely_range(part: int, whole: int) -> list[float] | None:
    """Where the true share probably lies (95% Wilson interval). Few messages give a wide range."""
    if not whole:
        return None
    z, share = 1.96, part / whole
    middle = (share + z * z / (2 * whole)) / (1 + z * z / whole)
    spread = z * math.sqrt(share * (1 - share) / whole + z * z / (4 * whole * whole)) / (1 + z * z / whole)
    return [round(max(0, middle - spread), 3), round(min(1, middle + spread), 3)]


def measure(counts: dict, wanted: tuple[str, ...] = WARNINGS) -> dict:
    """Turn the band counts of one version into scores. "wanted" holds the bands that count as a warning."""

    def split(label: str) -> tuple[int, int]:
        warned = sum(number for band, number in counts[label].items() if band in wanted)
        return warned, sum(counts[label].values()) - warned

    def share(part: int, whole: int) -> float | None:
        return round(part / whole, 3) if whole else None

    (caught, missed), (false_alarms, quiet) = split("scam"), split("genuine")
    return {
        "caught": caught,
        "missed": missed,
        "false_alarms": false_alarms,
        "quiet": quiet,
        "precision": share(caught, caught + false_alarms),
        "recall": share(caught, caught + missed),
        "recall_range": likely_range(caught, caught + missed),
        "f1": share(2 * caught, 2 * caught + false_alarms + missed),
        "false_alarm_rate": share(false_alarms, false_alarms + quiet),
        "false_alarm_range": likely_range(false_alarms, false_alarms + quiet),
    }


def model_band(message: str) -> RiskBand:
    """What the text model says without the rules. It never gives High risk."""
    if skipped := check_input(message):
        return skipped
    return "SUSPICIOUS_VERIFY" if (model.score(message) or 0) >= MODEL_LIMIT else "NO_CLEAR_SCAM_SIGNALS"


def evaluate(rows: list[dict]) -> dict:
    """Count the bands for rules only, model only and both. "Both" is the function that the website calls."""
    with patch.object(model, "MODEL", None):
        rules = [analyze(row["text"]).risk_band for row in rows]
    versions = {
        "rules": rules,
        "model": [model_band(row["text"]) for row in rows],
        "both": [analyze(row["text"]).risk_band for row in rows],
    }
    counts = {}
    for version, bands in versions.items():
        found = Counter((int(row["label"]), band) for row, band in zip(rows, bands))
        counts[version] = {
            name: {band: found[label, band] for band in get_args(RiskBand)} for name, label in (("scam", 1), ("genuine", 0))
        }
    return counts


def main() -> None:
    if RESULTS.exists():
        sys.exit("The final test has already been run. A second run after a change would not be a fair test.")
    if model.MODEL is None:
        sys.exit("app/model.json is missing, so this would not test the finished tool.")
    test_sets = {name: read_test_set(name) for name in TEST_SETS}
    results = {"about": {"date": date.today().isoformat(), "fingerprint": fingerprint()}}
    results |= {name: evaluate(rows) for name, rows in test_sets.items()}
    RESULTS.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8", newline="\n")
    for name in TEST_SETS:
        for version, counts in results[name].items():
            print(name, version, "any warning", measure(counts))
            print(name, version, "high risk", measure(counts, ("HIGH_RISK",)))


if __name__ == "__main__":
    main()
