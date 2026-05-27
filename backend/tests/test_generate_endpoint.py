from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import main
from generation.repo_fetcher import RepoContents
from routers import generate as gen_router

TOKEN = "secret-token"
AUTH = {"X-Access-Token": TOKEN}


@pytest.fixture
def client(monkeypatch):
    def fake_fetch(info, **kwargs):
        return RepoContents(
            name="demo",
            description="d",
            url="https://github.com/o/demo",
            primary_language="Python",
            files=[],
        )

    def fake_generate(prompt, *, model, api_key=None, **kwargs):
        fake_generate.last_api_key = api_key
        return "## Overview\n\nIt works.", model, "{}"

    monkeypatch.setattr(gen_router, "fetch_github_repo", fake_fetch)
    monkeypatch.setattr(gen_router, "generate_documentation", fake_generate)
    monkeypatch.setattr(gen_router.settings, "ANTHROPIC_API_KEY", "server-key")
    monkeypatch.setattr(gen_router.settings, "ACCESS_TOKEN", TOKEN)
    monkeypatch.setattr(gen_router.settings, "RATE_LIMIT_PER_MINUTE", 0)
    fake_generate.last_api_key = None
    return TestClient(main.app), fake_generate


def test_valid_token_generates(client):
    c, fake = client
    r = c.post(
        "/api/generate",
        json={"repo_url": "https://github.com/o/demo", "criteria": ["beginner"]},
        headers=AUTH,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["repository_name"] == "demo"
    assert "<summary>Overview</summary>" in data["documentation_html"]
    assert data["target_audience"] is not None
    assert fake.last_api_key == "server-key"  # token path uses the server key


def test_missing_auth_is_rejected(client):
    c, _ = client
    r = c.post("/api/generate", json={"repo_url": "https://github.com/o/demo", "criteria": []})
    assert r.status_code == 401


def test_wrong_token_is_rejected(client):
    c, _ = client
    r = c.post(
        "/api/generate",
        json={"repo_url": "https://github.com/o/demo", "criteria": []},
        headers={"X-Access-Token": "nope"},
    )
    assert r.status_code == 401


def test_invalid_url_returns_400(client):
    c, _ = client
    r = c.post(
        "/api/generate",
        json={"repo_url": "https://example.com/x", "criteria": ["beginner"]},
        headers=AUTH,
    )
    assert r.status_code == 400


def test_no_criteria_rejected(client):
    c, _ = client
    r = c.post(
        "/api/generate",
        json={"repo_url": "https://github.com/o/demo", "criteria": []},
        headers=AUTH,
    )
    assert r.status_code == 400


def test_byok_key_overrides_and_needs_no_token(client):
    c, fake = client
    r = c.post(
        "/api/generate",
        json={"repo_url": "https://github.com/o/demo", "criteria": ["beginner"]},
        headers={"Authorization": "Bearer user-key"},
    )
    assert r.status_code == 200
    assert fake.last_api_key == "user-key"
