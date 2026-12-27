import re

import pytest
from fastapi.testclient import TestClient

from app.analyzer import analyze
from app.main import STATIC_DIR, app

client = TestClient(app)

SAMPLES = re.findall(r'name: "([^"]+)",\s*text: "([^"]+)"', (STATIC_DIR / "samples.js").read_text(encoding="utf-8"))


def test_page_says_the_messages_are_not_real():
    response = client.get("/practice")
    assert response.status_code == 200
    assert "We wrote these messages for practice. They are not real messages or real companies." in response.text
    assert "Not proof or an accusation. English only." in response.text


@pytest.mark.parametrize("page", ["/", "/practice", "/evidence"])
def test_every_page_links_to_all_three(page):
    text = client.get(page).text
    for link in ("/", "/practice", "/evidence"):
        assert f'<a href="{link}"' in text
    assert f'<a href="{page}" aria-current="page">' in text


def test_only_the_ordinary_message_has_no_warning_signs():
    # Practice asks people to find these signs, so a rule change must not quietly remove them.
    signs = {name: len(analyze(text).red_flags) for name, text in SAMPLES}
    assert len(signs) == 5
    assert [name for name, count in signs.items() if count == 0] == ["Ordinary interview"]


def test_sample_names_do_not_give_the_answers_away():
    page = client.get("/practice").text + (STATIC_DIR / "practice.js").read_text(encoding="utf-8")
    assert not [name for name, _ in SAMPLES if name in page]
