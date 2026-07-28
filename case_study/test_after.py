"""
CASE STUDY - "AFTER" test suite.

This file contains the original test PLUS the debug-flag-specific test
that was added once the limitation was discovered. Run this against
the same weakening mutant to reproduce the FAILED result described in
the report's case study (the mutant is now correctly caught).

Run it with:
    set APP_MODULE=app_mutant_bola_weakening
    python -m pytest -v case_study/test_after.py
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


def test_get_other_users_note_robust(client):
    """The ORIGINAL test - kept unchanged. Still can't see the mutant
    on its own, but is no longer the only line of defense."""
    r = client.get("/notes/101", headers={"X-User-Id": "2"})
    assert r.status_code == 403


def test_get_other_users_note_with_debug_robust(client):
    """The FIX - added after the limitation was discovered. This test
    specifically tries the exact condition the weakening mutant
    introduced (the debug flag), and catches it."""
    r = client.get("/notes/101?debug=true", headers={"X-User-Id": "2"})
    assert r.status_code == 403
