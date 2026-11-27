"""SQLite approval/idempotency example for an atomic report-record write.

This intentionally limits the side effect to this database transaction. Exactly
once delivery to an external service would require a different protocol.
"""

import hashlib
import json
import sqlite3
from pathlib import Path


class ApprovalGate:
    def __init__(self, path: str | Path):
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS calls "
            "(key TEXT PRIMARY KEY, digest TEXT, state TEXT, body TEXT)"
        )
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS reports "
            "(key TEXT PRIMARY KEY, body TEXT)"
        )

    def close(self):
        self.db.close()

    def request(self, key: str, body: dict):
        text = json.dumps(body, sort_keys=True, ensure_ascii=False)
        digest = hashlib.sha256(text.encode()).hexdigest()
        self.db.execute(
            "INSERT OR IGNORE INTO calls VALUES (?, ?, ?, ?)",
            (key, digest, "pending", text),
        )
        row = self.db.execute(
            "SELECT digest, state FROM calls WHERE key = ?", (key,)
        ).fetchone()
        if row[0] != digest:
            raise ValueError("idempotency key reused with different arguments")
        return row[1]

    def decide(self, key: str, approved: bool):
        changed = self.db.execute(
            "UPDATE calls SET state = ? WHERE key = ? AND state = ?",
            ("approved" if approved else "denied", key, "pending"),
        ).rowcount
        if not changed:
            raise ValueError("not pending")

    def execute(self, key: str):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row = self.db.execute(
                "SELECT state, body FROM calls WHERE key = ?", (key,)
            ).fetchone()
            if row is None or row[0] not in {"approved", "completed"}:
                raise PermissionError("approval required")
            self.db.execute(
                "INSERT OR IGNORE INTO reports VALUES (?, ?)", (key, row[1])
            )
            self.db.execute(
                "UPDATE calls SET state = ? WHERE key = ?", ("completed", key)
            )
            self.db.execute("COMMIT")
            return json.loads(row[1])
        except Exception:
            self.db.execute("ROLLBACK")
            raise


if __name__ == "__main__":
    gate = ApprovalGate(":memory:")
    gate.request("report-1", {"summary": "One quantity mismatch"})
    gate.decide("report-1", True)
    print(gate.execute("report-1"))
    gate.close()
