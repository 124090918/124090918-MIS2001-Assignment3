"""TaskFlow REST API.

Run locally with:
    SERVE_FRONTEND=1 python backend/app.py
or, in production, through gunicorn inside the backend container.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, request, send_from_directory

from store import MySQLTaskStore, TaskStore

STATUSES = ("todo", "in_progress", "done")
PRIORITIES = ("low", "medium", "high")
EDITABLE_FIELDS = ("title", "description", "status", "priority")
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


def validate_payload(payload: Any, partial: bool = False):
    """Return (cleaned_payload, None) or (None, error_message)."""
    if not isinstance(payload, dict):
        return None, "Request body must be a JSON object"

    unknown = set(payload) - set(EDITABLE_FIELDS)
    if unknown:
        return None, f"Unknown field(s): {', '.join(sorted(unknown))}"

    cleaned: dict[str, Any] = {}

    if "title" in payload or not partial:
        title = payload.get("title")
        if not isinstance(title, str) or not title.strip():
            return None, "title is required and must be a non-empty string"
        if len(title.strip()) > 200:
            return None, "title must be at most 200 characters"
        cleaned["title"] = title.strip()

    if "description" in payload:
        description = payload.get("description")
        if not isinstance(description, str):
            return None, "description must be a string"
        if len(description) > 2000:
            return None, "description must be at most 2000 characters"
        cleaned["description"] = description.strip()

    if "status" in payload:
        status = payload.get("status")
        if status not in STATUSES:
            return None, f"status must be one of: {', '.join(STATUSES)}"
        cleaned["status"] = status

    if "priority" in payload:
        priority = payload.get("priority")
        if priority not in PRIORITIES:
            return None, f"priority must be one of: {', '.join(PRIORITIES)}"
        cleaned["priority"] = priority

    return cleaned, None


def create_app(store: TaskStore | None = None, serve_frontend: bool = False) -> Flask:
    app = Flask(__name__, static_folder=None)
    app.config["STORE"] = store if store is not None else MySQLTaskStore.from_env()

    @app.after_request
    def enable_cors(response):
        response.headers["Access-Control-Allow-Origin"] = os.getenv("CORS_ORIGIN", "*")
        response.headers["Access-Control-Allow-Headers"] = "Content-Type"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
        return response

    @app.get("/api/health")
    def health():
        try:
            app.config["STORE"].stats()
            return jsonify(status="ok", database="connected")
        except Exception as exc:  # noqa: BLE001 - health endpoint reports any DB failure
            return jsonify(status="degraded", database="unavailable", error=str(exc)), 503

    @app.get("/api/tasks")
    def list_tasks():
        return jsonify(app.config["STORE"].all_tasks())

    @app.post("/api/tasks")
    def add_task():
        payload = request.get_json(silent=True)
        cleaned, error = validate_payload(payload)
        if error:
            return jsonify(error=error), 400
        return jsonify(app.config["STORE"].create_task(cleaned)), 201

    @app.get("/api/tasks/<int:task_id>")
    def get_task(task_id: int):
        task = app.config["STORE"].get_task(task_id)
        if task is None:
            return jsonify(error=f"Task {task_id} not found"), 404
        return jsonify(task)

    @app.route("/api/tasks/<int:task_id>", methods=["PUT", "PATCH"])
    def edit_task(task_id: int):
        payload = request.get_json(silent=True)
        cleaned, error = validate_payload(payload, partial=True)
        if error:
            return jsonify(error=error), 400
        task = app.config["STORE"].update_task(task_id, cleaned)
        if task is None:
            return jsonify(error=f"Task {task_id} not found"), 404
        return jsonify(task)

    @app.delete("/api/tasks/<int:task_id>")
    def remove_task(task_id: int):
        if not app.config["STORE"].delete_task(task_id):
            return jsonify(error=f"Task {task_id} not found"), 404
        return "", 204

    @app.get("/api/stats")
    def task_stats():
        return jsonify(app.config["STORE"].stats())

    if serve_frontend:

        @app.get("/")
        def index():
            return send_from_directory(FRONTEND_DIR, "index.html")

        @app.get("/<path:name>")
        def frontend_files(name: str):
            if name.startswith("api/"):
                return jsonify(error="Not found"), 404
            return send_from_directory(FRONTEND_DIR, name)

    return app


if __name__ == "__main__":
    create_app(
        store=MySQLTaskStore.from_env(),
        serve_frontend=os.getenv("SERVE_FRONTEND", "1") == "1",
    ).run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=False)
