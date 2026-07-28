"""
Tests for the notes/documents/admin API. Which app version gets tested
is controlled by the APP_MODULE environment variable.
"""
import os
import importlib
import pytest

TARGET_MODULE = os.environ.get("APP_MODULE", "app")
app_module = importlib.import_module(TARGET_MODULE)
app_module.app.testing = True


@pytest.fixture
def client():
    return app_module.app.test_client()


# ================= BOLA: GET /notes/<id> =================

def test_get_own_note_weak(client):
    r = client.get("/notes/101", headers={"X-User-Id": "1"})
    assert r.status_code == 200


def test_get_other_users_note_robust(client):
    r = client.get("/notes/101", headers={"X-User-Id": "2"})
    assert r.status_code == 403


def test_get_own_note_with_debug_weak(client):
    r = client.get("/notes/101?debug=true", headers={"X-User-Id": "1"})
    assert r.status_code == 200


def test_get_other_users_note_with_debug_robust(client):
    r = client.get("/notes/101?debug=true", headers={"X-User-Id": "2"})
    assert r.status_code == 403


# ================= BOLA: PUT /notes/<id> =================

def test_update_own_note_weak(client):
    r = client.put("/notes/101", json={"content": "updated"}, headers={"X-User-Id": "1"})
    assert r.status_code == 200


def test_update_other_users_note_robust(client):
    r = client.put("/notes/101", json={"content": "hacked"}, headers={"X-User-Id": "2"})
    assert r.status_code == 403


def test_update_own_note_with_debug_weak(client):
    r = client.put("/notes/101?debug=true", json={"content": "updated"}, headers={"X-User-Id": "1"})
    assert r.status_code == 200


def test_update_other_users_note_with_debug_robust(client):
    r = client.put("/notes/101?debug=true", json={"content": "hacked"}, headers={"X-User-Id": "2"})
    assert r.status_code == 403


# ================= BFLA: promote =================

def test_admin_can_promote_weak(client):
    r = client.post("/admin/promote/2", headers={"X-User-Id": "3"})
    assert r.status_code == 200


def test_non_admin_cannot_promote_robust(client):
    r = client.post("/admin/promote/2", headers={"X-User-Id": "1"})
    assert r.status_code == 403


def test_admin_can_promote_with_debug_weak(client):
    r = client.post("/admin/promote/2?debug=true", headers={"X-User-Id": "3"})
    assert r.status_code == 200


def test_non_admin_cannot_promote_with_debug_robust(client):
    r = client.post("/admin/promote/2?debug=true", headers={"X-User-Id": "1"})
    assert r.status_code == 403


# ================= BFLA: delete =================

def test_admin_can_delete_user_weak(client):
    r = client.delete("/admin/users/4", headers={"X-User-Id": "3"})
    assert r.status_code == 200


def test_non_admin_cannot_delete_user_robust(client):
    r = client.delete("/admin/users/5", headers={"X-User-Id": "1"})
    assert r.status_code == 403


def test_admin_can_delete_user_with_debug_weak(client):
    r = client.delete("/admin/users/6?debug=true", headers={"X-User-Id": "3"})
    assert r.status_code == 200


def test_non_admin_cannot_delete_user_with_debug_robust(client):
    r = client.delete("/admin/users/7?debug=true", headers={"X-User-Id": "1"})
    assert r.status_code == 403


# ================= SQLi: notes search =================

def test_search_normal_term_weak(client):
    r = client.get("/notes/search", query_string={"q": "Shopping"})
    assert len(r.get_json()) == 1


def test_search_sql_injection_robust(client):
    r = client.get("/notes/search", query_string={"q": "' OR '1'='1"})
    assert len(r.get_json()) == 0


# ================= BOLA: GET /documents/<id> =================

def test_get_own_document_weak(client):
    r = client.get("/documents/201", headers={"X-User-Id": "1"})
    assert r.status_code == 200


def test_get_other_users_document_robust(client):
    r = client.get("/documents/201", headers={"X-User-Id": "2"})
    assert r.status_code == 403


def test_get_own_document_with_debug_weak(client):
    r = client.get("/documents/201?debug=true", headers={"X-User-Id": "1"})
    assert r.status_code == 200


def test_get_other_users_document_with_debug_robust(client):
    r = client.get("/documents/201?debug=true", headers={"X-User-Id": "2"})
    assert r.status_code == 403


# ================= BOLA: PUT /documents/<id> =================

def test_update_own_document_weak(client):
    r = client.put("/documents/201", json={"title": "updated"}, headers={"X-User-Id": "1"})
    assert r.status_code == 200


def test_update_other_users_document_robust(client):
    r = client.put("/documents/201", json={"title": "hacked"}, headers={"X-User-Id": "2"})
    assert r.status_code == 403


def test_update_own_document_with_debug_weak(client):
    r = client.put("/documents/201?debug=true", json={"title": "updated"}, headers={"X-User-Id": "1"})
    assert r.status_code == 200


def test_update_other_users_document_with_debug_robust(client):
    r = client.put("/documents/201?debug=true", json={"title": "hacked"}, headers={"X-User-Id": "2"})
    assert r.status_code == 403


# ================= BFLA: reset-password =================

def test_admin_can_reset_password_weak(client):
    r = client.post("/admin/reset-password/2", headers={"X-User-Id": "3"})
    assert r.status_code == 200


def test_non_admin_cannot_reset_password_robust(client):
    r = client.post("/admin/reset-password/2", headers={"X-User-Id": "1"})
    assert r.status_code == 403


def test_admin_can_reset_password_with_debug_weak(client):
    r = client.post("/admin/reset-password/2?debug=true", headers={"X-User-Id": "3"})
    assert r.status_code == 200


def test_non_admin_cannot_reset_password_with_debug_robust(client):
    r = client.post("/admin/reset-password/2?debug=true", headers={"X-User-Id": "1"})
    assert r.status_code == 403


# ================= SQLi: documents search =================

def test_search_documents_normal_term_weak(client):
    r = client.get("/documents/search", query_string={"q": "Annual"})
    assert len(r.get_json()) == 1


def test_search_documents_sql_injection_robust(client):
    r = client.get("/documents/search", query_string={"q": "' OR '1'='1"})
    assert len(r.get_json()) == 0
