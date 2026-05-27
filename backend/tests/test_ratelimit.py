from types import SimpleNamespace

import pytest
from fastapi import HTTPException

import config
import ratelimit
from ratelimit import rate_limit


def _req(ip: str = "1.2.3.4"):
    return SimpleNamespace(client=SimpleNamespace(host=ip))


def test_allows_up_to_limit_then_blocks(monkeypatch):
    ratelimit._hits.clear()
    monkeypatch.setattr(config.settings, "RATE_LIMIT_PER_MINUTE", 2)
    rate_limit(_req())
    rate_limit(_req())
    with pytest.raises(HTTPException) as exc:
        rate_limit(_req())
    assert exc.value.status_code == 429


def test_separate_ips_have_separate_budgets(monkeypatch):
    ratelimit._hits.clear()
    monkeypatch.setattr(config.settings, "RATE_LIMIT_PER_MINUTE", 1)
    rate_limit(_req("1.1.1.1"))
    rate_limit(_req("2.2.2.2"))  # different IP, still allowed


def test_zero_disables_limit(monkeypatch):
    ratelimit._hits.clear()
    monkeypatch.setattr(config.settings, "RATE_LIMIT_PER_MINUTE", 0)
    for _ in range(100):
        rate_limit(_req())
