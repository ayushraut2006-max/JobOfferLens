import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_reports_ok():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_home_page_has_message_box_and_notice():
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert 'id="message"' in response.text
    assert "Not proof or an accusation. English only." in response.text


@pytest.mark.parametrize(
    "path",
    [
        "/static/styles.css",
        "/static/evidence.css",
        "/static/practice.css",
        "/static/practice.js",
        "/static/samples.js",
        "/static/island.js",
        "/static/screener.js",
        "/static/result.js",
        "/static/help.js",
        "/static/addresses.js",
        "/static/sheet.js",
        "/static/reasons.js",
        "/static/logo.svg",
        "/static/fonts/anek-latin.woff2",
        "/static/fonts/anek-latin-ext.woff2",
        "/static/fonts/OFL.txt",
    ],
)
def test_page_files_are_served(path):
    assert client.get(path).status_code == 200


@pytest.mark.parametrize(
    "path",
    ["/app/main.py", "/CLAUDE.md", "/requirements.txt", "/static/../main.py", "/static/%2e%2e/main.py"],
)
def test_project_files_are_not_public(path):
    assert client.get(path).status_code == 404


def test_help_gives_the_official_ways_to_report_fraud():
    page = client.get("/").text
    assert 'href="tel:1930"' in page
    assert 'href="https://cybercrime.gov.in"' in page


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json", "/app/model.json", "/.env", "/static/../main.py"])
def test_api_descriptions_and_project_files_are_not_public(path):
    assert client.get(path).status_code == 404


def test_other_websites_may_not_use_the_api_from_a_browser():
    reply = client.post("/api/analyze", json={"message": "Is this job real?"}, headers={"Origin": "https://other.example"})
    assert "access-control-allow-origin" not in reply.headers


@pytest.mark.parametrize("path", ["/", "/practice", "/evidence", "/static/screener.js", "/api/health", "/missing"])
def test_every_reply_has_the_security_headers(path):
    headers = client.get(path).headers
    policy = headers["content-security-policy"].split("; ")
    assert "default-src 'self'" in policy
    assert "frame-ancestors 'none'" in policy
    assert headers["x-frame-options"] == "DENY"
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["referrer-policy"] == "no-referrer"
