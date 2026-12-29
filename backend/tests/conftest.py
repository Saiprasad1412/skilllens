from collections import deque

import pytest


@pytest.fixture(autouse=True)
def isolate_request_budget(monkeypatch):
    """Each test represents a separate API process for rate limiting."""
    monkeypatch.setattr("backend.app.main.calls", deque())
