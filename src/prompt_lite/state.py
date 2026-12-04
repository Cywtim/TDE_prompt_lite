"""SQLite result journal for a single daily scheduler/partition owner."""
from __future__ import annotations

import asyncio
import json
import sqlite3
import time
from pathlib import Path


class State:
    def __init__(self, path: str | None):
        if path and str(path) != ":memory:":
            Path(path).expanduser().parent.mkdir(parents=True, exist_ok=True)
        # An empty filename opens a private temporary database. It can spill to disk.
        self.db = sqlite3.connect(str(Path(path).expanduser()) if path else "", timeout=15)
        # Concurrent first opens can receive SQLITE_BUSY immediately while switching to WAL.
        deadline = time.monotonic() + 15
        while True:
            try:
                self.db.execute("PRAGMA journal_mode=WAL").fetchone()
                break
            except sqlite3.OperationalError as exc:
                if str(exc) != "database is locked" or time.monotonic() >= deadline:
                    self.db.close()
                    raise
                time.sleep(0.05)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS system_prompts (
                sha256 TEXT PRIMARY KEY, content TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS results (
                job_key TEXT PRIMARY KEY, object_id TEXT NOT NULL, night INTEGER NOT NULL,
                selected INTEGER NOT NULL, status TEXT NOT NULL, label TEXT,
                preference TEXT, candidate INTEGER, finished TEXT NOT NULL,
                document TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS history ON results(object_id, night DESC, finished DESC)
                WHERE selected;
            CREATE INDEX IF NOT EXISTS classifications ON results(object_id, night DESC, finished DESC)
                WHERE status = 'classified';
        """)
        self.pending = []
        self.prompt_hashes = set()

    def archive_prompt(self, digest: str, system: str):
        if digest not in self.prompt_hashes:
            with self.db:
                self.db.execute("INSERT OR IGNORE INTO system_prompts VALUES (?,?)", (digest, system))
            self.prompt_hashes.add(digest)

    def cached(self, key: str) -> dict | None:
        row = self.db.execute("""SELECT document FROM results WHERE job_key=?
            AND status IN ('classified','not_selected','insufficient_data')""", (key,)).fetchone()
        return json.loads(row[0]) if row else None

    def history(self, object_id: str, night: int):
        selected = self.db.execute("""SELECT 1 FROM results WHERE object_id=?
            AND night <= ? AND selected LIMIT 1""", (object_id, night)).fetchone()
        prev = None
        if selected:
            row = self.db.execute("""SELECT job_key,night,label,preference,candidate,finished
                FROM results WHERE object_id=? AND night <= ? AND status='classified'
                ORDER BY night DESC,finished DESC LIMIT 1""", (object_id, night)).fetchone()
            if row:
                prev = dict(zip(("job_key", "as_of_night", "label", "unsure_preference",
                                 "tde_candidate", "finished_utc"), row))
                prev["tde_candidate"] = bool(prev["tde_candidate"])
        return bool(selected), prev

    async def save(self, result: dict):
        # Coalesce workers finishing together. Each caller waits for COMMIT before
        # exposing a result to its output writer.
        loop = asyncio.get_running_loop()
        done = loop.create_future()
        row = (result["job_key"], result["object_id"], result["as_of_night"],
               result["selected_now"], result["status"], result["label"],
               result["unsure_preference"], result["tde_candidate"], result["finished_utc"],
               json.dumps(result, ensure_ascii=False, separators=(",", ":"), allow_nan=False))
        if not self.pending:
            loop.call_soon(self._flush)
        self.pending.append((row, done))
        await done

    def _flush(self):
        group, self.pending = self.pending, []
        if not group:
            return
        try:
            with self.db:
                self.db.executemany("INSERT OR REPLACE INTO results VALUES (?,?,?,?,?,?,?,?,?,?)",
                                    [row for row, _ in group])
        except sqlite3.Error as exc:
            for _, done in group:
                if not done.done():
                    done.set_exception(exc)
        else:
            for _, done in group:
                if not done.done():
                    done.set_result(None)

    def close(self):
        self._flush()
        self.db.close()
