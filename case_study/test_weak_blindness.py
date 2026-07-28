"""
CASE STUDY #3 - "A weak test cannot tell secure from broken."

This is a DIFFERENT lesson from case studies 1 and 2. Those showed a
specific missed scenario (the debug-flag bypass). This one shows
something more fundamental: a weak test's PASS result carries NO
information about whether the code is secure at all, because it
behaves IDENTICALLY whether the check exists or has been deleted
entirely.

Run it twice, against two completely different app versions, and
compare the results:

    set APP_MODULE=app
    python -m pytest -v case_study/test_weak_blindness.py

    set APP_MODULE=app_mutant_bfla_2
    python -m pytest -v case_study/test_weak_blindness.py

Expect the SAME result both times: 1 passed. One of these apps is
fully secure. The other has the admin role check deleted entirely.
The weak test cannot tell them apart.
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


def test_admin_can_delete_user_weak(client):
    """WEAK: only checks that an admin CAN delete a user. Never tries
    a non-admin, so it can never notice whether the role check exists
    at all. It only ever tests the case that succeeds either way."""
    r = client.delete("/admin/users/4", headers={"X-User-Id": "3"})
    assert r.status_code == 200
