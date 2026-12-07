"""Database access layer for TaskFlow.

The Flask application depends only on the TaskStore interface, which keeps the
web layer independent from the database driver and makes the API easy to test.
"""

from __future__ import annotations

import os
from typing import Any


class TaskStore:
    """Interface implemented by every storage backend."""

    def init_schema(self) -> None:
        raise NotImplementedError

    def all_tasks(self) -> list[dict[str, Any]]:
        raise NotImplementedError

    def get_task(self, task_id: int) -> dict[str, Any] | None:
        raise NotImplementedError

    def create_task(self, task: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    def update_task(self, task_id: int, changes: dict[str, Any]) -> dict[str, Any] | None:
        raise NotImplementedError

    def delete_task(self, task_id: int) -> bool:
        raise NotImplementedError

    def stats(self) -> dict[str, int]:
        raise NotImplementedError


class MySQLTaskStore(TaskStore):
    """Production store backed by a MySQL 8 server."""

    def __init__(self, host: str, port: int, database: str, user: str, password: str):
        self.config = {
            "host": host,
            "port": port,
            "database": database,
            "user": user,
            "password": password,
            "charset": "utf8mb4",
            "connection_timeout": 10,
        }

    @classmethod
    def from_env(cls) -> "MySQLTaskStore":
        return cls(
            host=os.getenv("DB_HOST", "127.0.0.1"),
            port=int(os.getenv("DB_PORT", "3306")),
            database=os.getenv("DB_NAME", "taskflow"),
            user=os.getenv("DB_USER", "taskflow"),
            password=os.getenv("DB_PASSWORD", "taskflowpass"),
        )

    def _connect(self):
        # Imported lazily so unit tests do not require the database driver.
        import mysql.connector

        return mysql.connector.connect(**self.config)

    def init_schema(self) -> None:
        conn = self._connect()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id          INT AUTO_INCREMENT PRIMARY KEY,
                    title       VARCHAR(200) NOT NULL,
                    description VARCHAR(2000) NOT NULL DEFAULT '',
                    status      VARCHAR(20) NOT NULL DEFAULT 'todo'
                                CHECK (status IN ('todo', 'in_progress', 'done')),
                    priority    VARCHAR(10) NOT NULL DEFAULT 'medium'
                                CHECK (priority IN ('low', 'medium', 'high')),
                    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                                ON UPDATE CURRENT_TIMESTAMP
                )
                """
            )
            conn.commit()
            cursor.close()
        finally:
            conn.close()

    def all_tasks(self) -> list[dict[str, Any]]:
        conn = self._connect()
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                "SELECT id, title, description, status, priority, created_at, updated_at "
                "FROM tasks ORDER BY id DESC"
            )
            rows = cursor.fetchall()
            cursor.close()
            return rows
        finally:
            conn.close()

    def get_task(self, task_id: int) -> dict[str, Any] | None:
        conn = self._connect()
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                "SELECT id, title, description, status, priority, created_at, updated_at "
                "FROM tasks WHERE id = %s",
                (task_id,),
            )
            row = cursor.fetchone()
            cursor.close()
            return row
        finally:
            conn.close()

    def create_task(self, task: dict[str, Any]) -> dict[str, Any]:
        conn = self._connect()
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                "INSERT INTO tasks (title, description, status, priority) "
                "VALUES (%s, %s, %s, %s)",
                (
                    task["title"],
                    task.get("description", ""),
                    task.get("status", "todo"),
                    task.get("priority", "medium"),
                ),
            )
            task_id = cursor.lastrowid
            conn.commit()
            cursor.close()
            return self.get_task(task_id)
        finally:
            conn.close()

    def update_task(self, task_id: int, changes: dict[str, Any]) -> dict[str, Any] | None:
        if not self.get_task(task_id):
            return None
        if changes:
            columns = ", ".join(f"{name} = %s" for name in changes)
            conn = self._connect()
            try:
                cursor = conn.cursor()
                cursor.execute(
                    f"UPDATE tasks SET {columns} WHERE id = %s",
                    (*changes.values(), task_id),
                )
                conn.commit()
                cursor.close()
            finally:
                conn.close()
        return self.get_task(task_id)

    def delete_task(self, task_id: int) -> bool:
        conn = self._connect()
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM tasks WHERE id = %s", (task_id,))
            deleted = cursor.rowcount > 0
            conn.commit()
            cursor.close()
            return deleted
        finally:
            conn.close()

    def stats(self) -> dict[str, int]:
        rows = self.all_tasks()
        result = {"total": len(rows), "todo": 0, "in_progress": 0, "done": 0}
        for row in rows:
            status = row["status"]
            if status in result:
                result[status] += 1
        return result


class InMemoryTaskStore(TaskStore):
    """Lightweight store used by the automated tests."""

    def __init__(self, seed: list[dict[str, Any]] | None = None):
        self._tasks: dict[int, dict[str, Any]] = {}
        self._next_id = 1
        for task in seed or []:
            self.create_task(task)

    def init_schema(self) -> None:
        return None

    def all_tasks(self) -> list[dict[str, Any]]:
        return [dict(task) for task in sorted(self._tasks.values(), key=lambda t: -t["id"])]

    def get_task(self, task_id: int) -> dict[str, Any] | None:
        task = self._tasks.get(task_id)
        return dict(task) if task else None

    def create_task(self, task: dict[str, Any]) -> dict[str, Any]:
        task_id = self._next_id
        self._next_id += 1
        created = {
            "id": task_id,
            "title": task["title"],
            "description": task.get("description", ""),
            "status": task.get("status", "todo"),
            "priority": task.get("priority", "medium"),
            "created_at": "2026-01-01T00:00:00",
            "updated_at": "2026-01-01T00:00:00",
        }
        self._tasks[task_id] = created
        return dict(created)

    def update_task(self, task_id: int, changes: dict[str, Any]) -> dict[str, Any] | None:
        task = self._tasks.get(task_id)
        if not task:
            return None
        task.update(changes)
        return dict(task)

    def delete_task(self, task_id: int) -> bool:
        return self._tasks.pop(task_id, None) is not None

    def stats(self) -> dict[str, int]:
        result = {"total": len(self._tasks), "todo": 0, "in_progress": 0, "done": 0}
        for task in self._tasks.values():
            result[task["status"]] += 1
        return result
