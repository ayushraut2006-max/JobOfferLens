"""Turn the final evaluation in ml/results.json into the scores part of the Evidence page.

The file has one entry per evaluation set, named as in ml/data/manifest.json, and an "about" entry that is not a set:

    {"about": {...},
     "eval_real": {
        "rules": {"scam": {"HIGH_RISK": 1, "NO_CLEAR_SCAM_SIGNALS": 2}, "genuine": {...}},
        "model": {...},
        "both": {...}
    }, "eval_naukrishield": {...}}

The counts are messages per risk band, and a band that is left out counts as zero.

ml/mistakes.json is optional and lists messages the tool got wrong, with personal details removed:

    {"eval_real": [{"label": "scam", "risk_band": "NO_CLEAR_SCAM_SIGNALS", "text": "...", "reason": "..."}]}
"""

import re
from html import escape

from ml.evaluate import WARNINGS, measure

SYSTEMS = {"both": "The tool: rules and text model", "rules": "Rules only", "model": "Text model only"}
BAND_NAMES = {
    "HIGH_RISK": "High risk",
    "SUSPICIOUS_VERIFY": "Verify first",
    "NO_CLEAR_SCAM_SIGNALS": "No clear scam signals",
    "NOT_JOB_RELATED": "Not a job message",
    "UNSUPPORTED_LANGUAGE": "Language not supported",
    "TOO_SHORT": "Too short",
}
MEASURES = {"Any warning": WARNINGS, "High risk only": ("HIGH_RISK",)}
PERSONAL = re.compile(r"[\w.+-]+@[\w-]+\.\w|\+?\d(?:[ -]?\d){8,}")

NOT_MEASURED = """    <section class="scores">
      <div class="panel">
        <h2>Scores on real messages</h2>
        <p><strong>Not measured yet.</strong> We will run the final test once the rules stop changing, and publish the result here even if it is low.</p>
      </div>
    </section>"""


def percent(share: float | None) -> str:
    return "n/a" if share is None else f"{100 * share:.0f}%"


def likely(limits: list[float]) -> str:
    return f"likely range {percent(limits[0])} to {percent(limits[1])}"


def check(name: str, result: dict, split: dict, mistakes: list[dict]) -> None:
    """Stop if the counts do not add up to the messages in the set, or a quoted message has contact details."""
    for system in SYSTEMS:
        for label in ("scam", "genuine"):
            bands = result[system][label]
            if unknown := bands.keys() - BAND_NAMES.keys():
                raise ValueError(f"{name}, {system}: unknown risk band {sorted(unknown)}")
            if sum(bands.values()) != split[label]:
                raise ValueError(f"{name}, {system}: {sum(bands.values())} {label} messages, but the set has {split[label]}")
    for mistake in mistakes:
        if PERSONAL.search(mistake["text"]):
            raise ValueError(f"{name}: remove the email address or phone number from this example: {mistake['text'][:40]}")


def row(name: str, *cells: str) -> str:
    return f'<tr><th scope="row">{name}</th>' + "".join(f"<td>{cell}</td>" for cell in cells) + "</tr>"


def table(head: list[str], rows: list[str]) -> str:
    cells = "".join(f'<th scope="col">{name}</th>' for name in head)
    return f'<div class="table-box"><table>\n<thead><tr>{cells}</tr></thead>\n<tbody>\n' + "\n".join(rows) + "\n</tbody>\n</table></div>"


def comparison(result: dict) -> str:
    rows = []
    for system, title in SYSTEMS.items():
        scores = measure(result[system])
        scams, genuine = scores["caught"] + scores["missed"], scores["false_alarms"] + scores["quiet"]
        rows.append(row(title, f"{scores['caught']} of {scams}", f"{scores['false_alarms']} of {genuine}"))
    return table(["", "Scams it warned about", "False warnings"], rows)


def confusion(result: dict) -> str:
    scam, genuine = result["both"]["scam"], result["both"]["genuine"]
    # The three main results are always shown. The others only when a message got one.
    shown = [band for place, band in enumerate(BAND_NAMES) if place < 3 or scam.get(band) or genuine.get(band)]
    rows = [row(BAND_NAMES[band], str(scam.get(band, 0)), str(genuine.get(band, 0))) for band in shown]
    return table(["Result", "Scam", "Genuine"], rows)


def rates(result: dict) -> str:
    rows = []
    for measure_name, bands in MEASURES.items():
        for system, title in SYSTEMS.items():
            # The text model can only add "Verify first", so it has no High risk score.
            if system == "model" and measure_name == "High risk only":
                continue
            scores = measure(result[system], bands)
            cells = (percent(scores[name]) for name in ("recall", "precision", "f1", "false_alarm_rate"))
            rows.append(row(f"{measure_name}<small>{title}</small>", *cells))
    return table(["", "Recall", "Precision", "F1", "False warnings"], rows)


def examples(mistakes: list[dict]) -> str:
    items = []
    for mistake in mistakes:
        kind = "Scam" if mistake["label"] == "scam" else "Genuine message"
        items.append(
            f"<li><strong>{kind}, result: {BAND_NAMES[mistake['risk_band']]}</strong>"
            f"<q>{escape(mistake['text'])}</q> {escape(mistake['reason'])}</li>"
        )
    if not items:
        return ""
    return "<h3>Some messages it got wrong</h3>\n<p>Personal details are removed.</p>\n<ul class=\"mistakes\">\n" + "\n".join(items) + "\n</ul>"


def section(title: str, intro: str, result: dict, mistakes: list[dict], note: str = "") -> str:
    scores, high = measure(result["both"]), measure(result["both"], ("HIGH_RISK",))
    scams, genuine = scores["caught"] + scores["missed"], scores["false_alarms"] + scores["quiet"]
    return f"""    <section class="scores">
      <div class="panel">
        <h2>{title}</h2>
        <p>{intro}</p>
        <div class="headline">
          <p><strong>{scores["caught"]} of {scams}</strong> scams got a warning ({percent(scores["recall"])}, {likely(scores["recall_range"])}). {high["caught"]} of them got High risk.</p>
          <p><strong>{scores["false_alarms"]} of {genuine}</strong> genuine messages got a warning they should not have ({likely(scores["false_alarm_range"])}).</p>
        </div>
        {note}
        <div class="data-columns">
          <div>
            <h3>What each part adds</h3>
            {comparison(result)}
            <h3>Every result the tool gave</h3>
            {confusion(result)}
          </div>
          <div>
            <h3>Rates</h3>
            <p>Recall is the share of scams that got a warning. Precision is the share of warnings that were about scams.</p>
            {rates(result)}
          </div>
        </div>
        {examples(mistakes)}
      </div>
    </section>"""


def build(results: dict | None, mistakes: dict[str, list[dict]], splits: dict) -> str:
    if results is None:
        return NOT_MEASURED
    for name in ("eval_real", "eval_naukrishield"):
        check(name, results[name], splits[name], mistakes.get(name, []))
    return "\n\n".join(
        [
            section(
                "Scores on real messages",
                "The datasets mark these messages as real. We never used them to write the rules or train the model, "
                "and we removed training messages that closely resemble them. "
                f"Only {splits['eval_real']['genuine']} are genuine. That is a small number, so the false warnings are a rough guide.",
                results["eval_real"],
                mistakes.get("eval_real", []),
                # Seen when the missed messages were read after the final test.
                "<p><strong>What it misses:</strong> many missed scams were fake interview invitations that read like real ones.</p>",
            ),
            section(
                "A second, separate test",
                f"These {splits['eval_naukrishield']['rows']} messages come from a dataset that does not say if they are real, "
                "so we do not mix them with the scores above. Some training messages came from the same dataset, so this test is easier.",
                results["eval_naukrishield"],
                mistakes.get("eval_naukrishield", []),
            ),
        ]
    )
