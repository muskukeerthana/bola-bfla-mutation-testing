"""
CASE STUDY #2 (BFLA) - "BEFORE" test suite.

Same story as the notes/GET case study, but for the promote endpoint.
Contains ONLY the original robust test - before the debug-flag
limitation was found. Run this against the BFLA weakening mutant to
reproduce the same kind of undetected-bug result.

Run it with:
    set APP_MODULE=app_mutant_bfla_3
    python -m pytest -v case_study/test_before_bfla.py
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
    """The ORIGINAL test - before the debug-flag limitation was found.
    It never tries the debug flag, so it cannot distinguish the
    weakening mutant from the secure baseline."""
    r = client.post("/admin/promote/2", headers={"X-User-Id": "1"})
    assert r.status_code == 403
