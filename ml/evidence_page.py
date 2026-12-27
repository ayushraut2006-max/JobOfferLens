"""Build the Evidence page from the project's own records, so that no number on it is typed in.

Run "python -m ml.evidence_page" after changing the data or the template.
"""

import json
from html import escape
from pathlib import Path
from string import Template

from app.links import NAMES

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "ml" / "data" / "manifest.json"
TEMPLATE = ROOT / "ml" / "evidence_template.html"
PAGE = ROOT / "app" / "static" / "evidence.html"

SPLIT_NAMES = {
    "train": "Writing the rules",
    "dev": "Checking changes",
    "eval_real": "Final test",
    "eval_naukrishield": "Second final test",
}


def count_by_origin(split: dict) -> dict[str, int]:
    """Count messages by what the dataset says they are. The keys look like "jobkavach / synthetic / scam"."""
    counts = dict.fromkeys(("real", "synthetic", "written", "translated", "not stated"), 0)
    for key, rows in split["by_source"].items():
        counts[key.split(" / ")[1]] += rows
    return counts


def split_row(name: str, split: dict) -> str:
    cells = "".join(f"<td>{split[column]:,}</td>" for column in ("rows", "scam", "genuine"))
    return f'<tr><th scope="row">{SPLIT_NAMES[name]}</th>{cells}</tr>'


def source_item(name: str, source: dict, splits: dict) -> str:
    used = sum(
        rows for split in splits.values() for key, rows in split["by_source"].items() if key.split(" / ")[0] == name
    )
    link = f'<a href="{escape(source["url"])}" target="_blank" rel="noopener noreferrer">{escape(source["title"])}</a>'
    return f"<li>{link}<br>{used:,} messages. By {escape(source['creator'])}. {escape(source['licence'])}.</li>"


def build() -> str:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    splits, sources = manifest["splits"], manifest["sources"]
    origins = count_by_origin(splits["train"])
    removed = {reason: sum(counts.values()) for reason, counts in manifest["removed"].items()}

    def lines(items):
        return "\n".join(" " * 12 + item for item in items)

    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(
        used=f"{sum(split['rows'] for split in splits.values()):,}",
        source_count=len(sources),
        splits=lines(split_row(name, split) for name, split in splits.items()),
        sources=lines(source_item(name, source, splits) for name, source in sources.items()),
        train_rows=f"{splits['train']['rows']:,}",
        real=f"{origins['real']:,}",
        synthetic=f"{origins['synthetic']:,}",
        written=f"{origins['written']:,}",
        translated=f"{origins['translated']:,}",
        not_stated=f"{origins['not stated']:,}",
        # See "Known limits" in ml/data/README.md: this dataset marks them as real, but they read like templates.
        template_like=splits["eval_real"]["by_source"]["indian_social / real / genuine"],
        final_genuine=splits["eval_real"]["genuine"],
        not_english=removed["Hinglish"] + removed["not clearly English"] + removed["not in Latin script"],
        near_copies=removed["near-copy of an evaluation row"] + removed["near-copy of a development row"],
        ai_prompts=removed["instruction to an AI, not a message"],
        exact_copies=removed["exact copy of an earlier row"],
        eval_genuine=splits["eval_real"]["genuine"] + splits["eval_naukrishield"]["genuine"],
        names=len(NAMES),
    )


if __name__ == "__main__":
    PAGE.write_text(build(), encoding="utf-8", newline="\n")
    print(f"Wrote {PAGE.relative_to(ROOT)}")
