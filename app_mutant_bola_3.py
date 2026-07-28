"""
MUTANT: Ownership-Check Weakening Operator, applied to GET /notes/<id>
(models BOLA, OWASP API1:2023). This is the exact mutant used in the
report's case study.
"""
import sqlite3
from flask import Flask, jsonify, request

app = Flask(__name__)

users = {
    1: {"name": "alice", "role": "user"},
    2: {"name": "bob", "role": "user"},
    3: {"name": "admin", "role": "admin"},
    4: {"name": "charlie", "role": "user"},
    5: {"name": "dave", "role": "user"},
    6: {"name": "eve", "role": "user"},
    7: {"name": "frank", "role": "user"},
}

notes = {
    101: {"owner_id": 1, "content": "alice's private note"},
    102: {"owner_id": 2, "content": "bob's private note"},
}

documents = {
    201: {"owner_id": 1, "title": "Alice's Annual Report"},
    202: {"owner_id": 2, "title": "Bob's Quarterly Report"},
}

db = sqlite3.connect(":memory:", check_same_thread=False)
db.execute("CREATE TABLE notes_db (id INTEGER PRIMARY KEY, owner_id INTEGER, title TEXT)")
db.execute("INSERT INTO notes_db VALUES (101, 1, 'Shopping List')")
db.execute("INSERT INTO notes_db VALUES (102, 2, 'Meeting Notes')")
db.execute("CREATE TABLE documents_db (id INTEGER PRIMARY KEY, owner_id INTEGER, title TEXT)")
db.execute("INSERT INTO documents_db VALUES (201, 1, 'Annual Report')")
db.execute("INSERT INTO documents_db VALUES (202, 2, 'Quarterly Report')")
db.commit()


def current_user():
    return int(request.headers.get("X-User-Id"))


@app.route("/notes/<int:note_id>")
def get_note(note_id):
    note = notes[note_id]
    # MUTATION: check weakened with a hidden bypass here.
    if note["owner_id"] != current_user() and request.args.get("debug") != "true":
        return jsonify({"error": "forbidden"}), 403
    return jsonify(note)


@app.route("/notes/<int:note_id>", methods=["PUT"])
def update_note(note_id):
    note = notes[note_id]
    if note["owner_id"] != current_user():          # <-- OWNERSHIP CHECK
        return jsonify({"error": "forbidden"}), 403
    note["content"] = request.json.get("content", note["content"])
    return jsonify(note)


@app.route("/documents/<int:doc_id>")
def get_document(doc_id):
    doc = documents[doc_id]
    if doc["owner_id"] != current_user():          # <-- OWNERSHIP CHECK
        return jsonify({"error": "forbidden"}), 403
    return jsonify(doc)


@app.route("/documents/<int:doc_id>", methods=["PUT"])
def update_document(doc_id):
    doc = documents[doc_id]
    if doc["owner_id"] != current_user():          # <-- OWNERSHIP CHECK
        return jsonify({"error": "forbidden"}), 403
    doc["title"] = request.json.get("title", doc["title"])
    return jsonify(doc)


@app.route("/admin/promote/<int:user_id>", methods=["POST"])
def promote_user(user_id):
    if users[current_user()]["role"] != "admin":      # <-- ROLE CHECK
        return jsonify({"error": "forbidden"}), 403
    users[user_id]["role"] = "admin"
    return jsonify({"status": "promoted"})


@app.route("/admin/users/<int:user_id>", methods=["DELETE"])
def delete_user(user_id):
    if users[current_user()]["role"] != "admin":      # <-- ROLE CHECK
        return jsonify({"error": "forbidden"}), 403
    del users[user_id]
    return jsonify({"status": "deleted"})


@app.route("/admin/reset-password/<int:user_id>", methods=["POST"])
def reset_password(user_id):
    if users[current_user()]["role"] != "admin":      # <-- ROLE CHECK
        return jsonify({"error": "forbidden"}), 403
    users[user_id]["password_reset"] = True
    return jsonify({"status": "password reset"})


@app.route("/notes/search")
def search_notes():
    term = request.args.get("q", "")
    cursor = db.execute(
        "SELECT id, title FROM notes_db WHERE title LIKE ?",   # <-- PARAMETERIZED
        (f"%{term}%",)
    )
    return jsonify([{"id": r[0], "title": r[1]} for r in cursor.fetchall()])


@app.route("/documents/search")
def search_documents():
    term = request.args.get("q", "")
    cursor = db.execute(
        "SELECT id, title FROM documents_db WHERE title LIKE ?",   # <-- PARAMETERIZED
        (f"%{term}%",)
    )
    return jsonify([{"id": r[0], "title": r[1]} for r in cursor.fetchall()])


if __name__ == "__main__":
    app.run(debug=True)
