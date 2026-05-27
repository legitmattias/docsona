import json
from types import SimpleNamespace

import pytest

from generation import llm_service


def _fake_response(text: str):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=text))]
    )


def test_returns_text_model_and_params(monkeypatch):
    captured = {}

    def fake_completion(**kwargs):
        captured.update(kwargs)
        return _fake_response("# Docs")

    monkeypatch.setattr(llm_service.litellm, "completion", fake_completion)

    text, model, params_json = llm_service.generate_documentation(
        "prompt", model="anthropic/claude-sonnet-4-6"
    )

    assert text == "# Docs"
    assert model == "anthropic/claude-sonnet-4-6"
    assert json.loads(params_json)["model"] == "anthropic/claude-sonnet-4-6"
    # No BYOK key supplied -> none forwarded (litellm uses the env key).
    assert "api_key" not in captured


def test_byok_key_is_forwarded(monkeypatch):
    captured = {}

    def fake_completion(**kwargs):
        captured.update(kwargs)
        return _fake_response("ok")

    monkeypatch.setattr(llm_service.litellm, "completion", fake_completion)

    llm_service.generate_documentation(
        "prompt", model="m", api_key="sk-user-key"
    )

    assert captured["api_key"] == "sk-user-key"


def test_llm_error_becomes_runtime_error(monkeypatch):
    def boom(**kwargs):
        raise Exception("network down")

    monkeypatch.setattr(llm_service.litellm, "completion", boom)

    with pytest.raises(RuntimeError):
        llm_service.generate_documentation("prompt", model="m")
