"""
CASE STUDY #4 - "An overly permissive assertion accepts anything."

This is a DIFFERENT lesson again. Case study 1/2 showed a missing
scenario. Case study 3 showed a structurally blind weak test. This one
shows a common real mistake: a test that LOOKS like it checks the
right thing, but its assertion is written too loosely to ever fail.

Compare this to the correct version in test_app.py
(test_get_other_users_note_robust), which asserts:
    assert r.status_code == 403

This version instead asserts:
    assert r.status_code in (200, 403)

Run it against BOTH the secure app and a removal mutant:

    set APP_MODULE=app
    python -m pytest -v case_study/test_loose_assertion.py

    set APP_MODULE=app_mutant_bola_1
    python -m pytest -v case_study/test_loose_assertion.py

Expect the SAME result both times: 1 passed. The assertion accepts
200 OR 403, so it passes whether bob correctly gets blocked (403) or
incorrectly gets alice's note anyway (200) - it cannot fail either way.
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


def test_get_other_users_note_with_loose_assertion(client):
    """FLAWED: bob tries to read alice's note. The intent is to check
    he gets blocked - but the assertion accepts EITHER outcome, so it
    provides no real check at all."""
    r = client.get("/notes/101", headers={"X-User-Id": "2"})
    assert r.status_code in (200, 403)   # <-- too loose, accepts anything
