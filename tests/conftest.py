"""Keep automated tests isolated from cloud credentials and shared state."""

import os

os.environ["BIDMATE_TESTING"] = "1"

import pytest


@pytest.fixture(autouse=True)
def instant_start_for_legacy_tests(monkeypatch):
    """Skip the auction countdown during automated tests."""
    import main

    monkeypatch.setattr(main, "START_DELAY_SECONDS", 0)


@pytest.fixture(autouse=True)
def isolate_rate_limiter(monkeypatch):
    """Give each test an independent rate limiter."""
    import security

    monkeypatch.setattr(
        security,
        "limiter",
        security.RateLimiter()
    )