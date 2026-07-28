"""
CASE STUDY - "BEFORE" test suite.

This file contains ONLY the original robust test for the BOLA GET
endpoint - the test that existed before the debug-flag limitation was
discovered. Run this against the weakening mutant to reproduce the
PASSED result described in the report's case study (the mutant
survives, undetected, despite the test suite reporting a clean pass).

Run it with:
    set APP_MODULE=app_mutant_bola_weakening
    python -m pytest -v case_study/test_before.py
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
    """The ORIGINAL test - before the debug-flag limitation was found.
    It never tries the debug flag, so it cannot distinguish the
    weakening mutant from the secure baseline."""
    r = client.get("/notes/101", headers={"X-User-Id": "2"})
    assert r.status_code == 403
