"""Keeps violations and reviewer decisions in SQLite.

Usage: python -m auditor.storage out/results.jsonl
"""
import argparse
import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DEFAULT_DB = "out/audit.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS violations (
    id         INTEGER PRIMARY KEY,
    call_id    TEXT NOT NULL,
    rule_id    TEXT NOT NULL,
    turn_index INTEGER NOT NULL,           -- -1 means the whole call
    kind       TEXT NOT NULL CHECK (kind IN ('flagged', 'review')),
    severity   TEXT NOT NULL,
    message    TEXT NOT NULL,
    evidence   TEXT NOT NULL,
    confidence REAL NOT NULL,
    decision   TEXT CHECK (decision IN ('confirmed', 'rejected')),
    UNIQUE (call_id, rule_id, turn_index)  -- loading twice adds nothing
);
CREATE TABLE IF NOT EXISTS errors (
    source TEXT NOT NULL, line INTEGER NOT NULL, error TEXT NOT NULL,
    UNIQUE (source, line)
);
"""


@contextmanager
def connect(path: str = DEFAULT_DB):
    """Commits on success, rolls back on failure, and always closes."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    try:
        db.executescript(SCHEMA)
        with db:
            yield db
    finally:
        db.close()


def save(db: sqlite3.Connection, result: dict, source: str = "api"):
    if "error" in result:
        db.execute("INSERT OR REPLACE INTO errors VALUES (?, ?, ?)",
                   (source, result["line"], result["error"]))
        return
    for kind in ("flagged", "review"):
        for v in result[kind]:
            turn = -1 if v["turn_index"] is None else v["turn_index"]
            # OR IGNORE keeps any decision a reviewer has already made.
            db.execute(
                "INSERT OR IGNORE INTO violations (call_id, rule_id, turn_index, kind,"
                " severity, message, evidence, confidence) VALUES (?,?,?,?,?,?,?,?)",
                (v["call_id"], v["rule_id"], turn, kind, v["severity"],
                 v["message"], v["evidence"], v["confidence"]))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("results")
    parser.add_argument("--db", default=DEFAULT_DB)
    args = parser.parse_args()
    with connect(args.db) as db, open(args.results, encoding="utf-8") as f:
        for line in f:
            save(db, json.loads(line), source=args.results)
        count = db.execute("SELECT COUNT(*) FROM violations").fetchone()[0]
    print(f"{args.db} now holds {count} violations")


if __name__ == "__main__":
    main()
