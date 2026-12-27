import json
import re

from fastapi.testclient import TestClient

from app.main import app
from ml import evidence_page

client = TestClient(app)


def test_page_matches_the_records():
    # If this fails, run "python -m ml.evidence_page" and check what changed.
    assert evidence_page.PAGE.read_text(encoding="utf-8") == evidence_page.build()


def test_no_number_is_typed_into_the_template():
    text = re.sub(r"<[^>]*>", " ", evidence_page.TEMPLATE.read_text(encoding="utf-8"))
    # Only the years of the papers we credit.
    assert set(re.findall(r"\d+", text)) == {"2022", "2024", "2025"}


def test_every_message_is_counted_once_and_credited():
    manifest = json.loads(evidence_page.MANIFEST.read_text(encoding="utf-8"))
    page = client.get("/evidence").text
    for split in manifest["splits"].values():
        assert split["rows"] == split["scam"] + split["genuine"] == sum(split["by_source"].values())
    for source in manifest["sources"].values():
        assert source["url"] in page and source["licence"] in page


def test_page_says_which_messages_are_not_real():
    train = json.loads(evidence_page.MANIFEST.read_text(encoding="utf-8"))["splits"]["train"]
    origins = evidence_page.count_by_origin(train)
    assert sum(origins.values()) == train["rows"]
    page = client.get("/evidence").text
    for label, origin in {"marked real": "real", "synthetic": "synthetic", "written as examples": "written",
                          "translated": "translated", "where the dataset does not say": "not stated"}.items():
        assert f"<strong>{origins[origin]:,}</strong> {label}" in page


def test_both_pages_link_to_each_other():
    assert 'href="/evidence"' in client.get("/").text
    response = client.get("/evidence")
    assert response.status_code == 200
    assert 'href="/"' in response.text
    assert "Not proof or an accusation. English only." in response.text
