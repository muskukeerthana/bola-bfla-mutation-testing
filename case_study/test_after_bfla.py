"""
CASE STUDY #2 (BFLA) - "AFTER" test suite.

Contains the original test PLUS the debug-flag-specific test added
once the limitation was discovered. Run this against the same BFLA
weakening mutant to reproduce the fixed, correct result.

Run it with:
    set APP_MODULE=app_mutant_bfla_3
    python -m pytest -v case_study/test_after_bfla.py
"""
import os
import sys
import importlib
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

TARGET_MODULE = os.environ.get("APP_MODULE", "app")
app_module = importlib.import_module(TARGET_MODULE)
app_module.app.testing = True


@pytest.fixture
def client():
    return app_module.app.test_client()


def test_non_admin_cannot_promote_robust(client):
    """The ORIGINAL test - kept unchanged. Still can't see the mutant
    on its own, but is no longer the only line of defense."""
    r = client.post("/admin/promote/2", headers={"X-User-Id": "1"})
    assert r.status_code == 403


def test_non_admin_cannot_promote_with_debug_robust(client):
    """The FIX - added after the limitation was discovered. This test
    specifically tries the exact condition the weakening mutant
    introduced (the debug flag), and catches it."""
    r = client.post("/admin/promote/2?debug=true", headers={"X-User-Id": "1"})
    assert r.status_code == 403
