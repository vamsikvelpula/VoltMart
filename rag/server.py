"""
Flask API exposing the text-to-SQL RAG to the chatbot widget.

POST /ask  body: {"question": "..."}
   → {"sql": "...", "columns": [...], "rows": [[...]], "answer": "...", "error": null}

Run:
  python server.py    # listens on http://localhost:5050
"""
import json
import time
from pathlib import Path

from flask import Flask, request, jsonify
from flask_cors import CORS

from text_to_sql import ask

app = Flask(__name__)
CORS(app)

LOGINS_PATH = Path(__file__).parent / "admin_logins.json"
HISTORY_DIR = Path(__file__).parent / "chat_history"
HISTORY_DIR.mkdir(exist_ok=True)
MAX_HISTORY = 200  # cap stored messages per user


def load_logins():
    if not LOGINS_PATH.exists():
        return []
    return json.loads(LOGINS_PATH.read_text())


def history_path(customer_id) -> Path:
    return HISTORY_DIR / f"{int(customer_id)}.json"


def load_history(customer_id) -> list:
    p = history_path(customer_id)
    if not p.exists():
        return []
    try:
        return json.loads(p.read_text())
    except Exception:
        return []


def append_history(customer_id, role: str, content: str):
    p = history_path(customer_id)
    items = load_history(customer_id)
    items.append({"ts": int(time.time()), "role": role, "content": content})
    items = items[-MAX_HISTORY:]
    p.write_text(json.dumps(items))


@app.route("/health")
def health():
    return {"ok": True, "logins_loaded": len(load_logins())}


@app.route("/ask", methods=["POST"])
def ask_endpoint():
    data = request.get_json(silent=True) or {}
    question = (data.get("question") or "").strip()
    user = data.get("user")  # optional {customer_id, name, full_name, segment, ...}
    if not question:
        return jsonify({"error": "Missing 'question' field."}), 400

    # Pull last 6 messages for conversational context (only for logged-in users)
    history = []
    if user and user.get("customer_id"):
        history = load_history(user["customer_id"])[-6:]

    result = ask(question, user, history)

    # Persist the turn for logged-in users
    if user and user.get("customer_id") and not result.get("error"):
        append_history(user["customer_id"], "user", question)
        if result.get("answer"):
            append_history(user["customer_id"], "assistant", result["answer"])

    return jsonify(result)


@app.route("/history", methods=["GET"])
def get_history():
    cid = request.args.get("customer_id")
    if not cid:
        return jsonify({"history": []})
    return jsonify({"history": load_history(cid)})


@app.route("/history", methods=["DELETE"])
def delete_history():
    cid = request.args.get("customer_id")
    if not cid:
        return jsonify({"ok": False}), 400
    p = history_path(cid)
    if p.exists():
        p.unlink()
    return jsonify({"ok": True})


@app.route("/login", methods=["POST"])
def login_endpoint():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip().lower()
    password = data.get("password") or ""
    for u in load_logins():
        if u["username"] == username and u["password"] == password:
            return jsonify({"ok": True, "user": {
                "name": u["name"].split(" ")[0],
                "full_name": u["name"],
                "email": u["email"],
                "segment": u["segment"],
                "country": u["country"],
                "customer_id": u["customer_id"],
            }})
    return jsonify({"ok": False, "error": "Invalid username or password."}), 401


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5050, debug=True)
