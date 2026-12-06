"""Camada de memória persistente em SQLite (estado exato, pensamentos, interesses e chat)."""

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Tuple

from config import DB_PATH
from core.state import FoxState


class MemoryStore:
    """Gerencia o banco de dados do cérebro da raposa."""

    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS fox_state (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS thoughts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kind TEXT NOT NULL,          -- 'pensamento' | 'conclusao' | 'duvida'
                    content TEXT NOT NULL,
                    source TEXT DEFAULT '',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS interests (
                    topic TEXT PRIMARY KEY,
                    weight REAL NOT NULL DEFAULT 1.0,
                    notes TEXT DEFAULT '',
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS pending_questions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question TEXT NOT NULL,
                    origin TEXT NOT NULL,        -- 'usuario' | 'autonomo' | 'tv' | 'pc'
                    resolved INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS chat_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sender TEXT NOT NULL,        -- 'voce' | 'raposa'
                    message TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    @staticmethod
    def _now() -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # ---------- Estado Exato ----------
    def has_brain(self) -> bool:
        with self._connect() as conn:
            row = conn.execute("SELECT 1 FROM fox_state WHERE id = 1").fetchone()
            return row is not None

    def save_state(self, state: FoxState) -> None:
        payload = json.dumps(state.to_dict(), ensure_ascii=False)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO fox_state (id, payload, updated_at)
                VALUES (1, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    payload = excluded.payload,
                    updated_at = excluded.updated_at
                """,
                (payload, self._now()),
            )

    def load_state(self) -> Optional[FoxState]:
        with self._connect() as conn:
            row = conn.execute("SELECT payload FROM fox_state WHERE id = 1").fetchone()
            if not row:
                return None
            return FoxState.from_dict(json.loads(row["payload"]))

    # ---------- Pensamentos e Conclusões ----------
    def add_thought(self, content: str, kind: str = "pensamento", source: str = "") -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO thoughts (kind, content, source, created_at) VALUES (?, ?, ?, ?)",
                (kind, content.strip(), source, self._now()),
            )

    def get_recent_thoughts(self, limit: int = 40) -> List[Dict[str, str]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT kind, content, source, created_at FROM thoughts ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    # ---------- Interesses Emergentes (Cérebro em Construção) ----------
    def reinforce_interest(self, topic: str, delta: float = 1.0, note: str = "") -> None:
        topic_clean = topic.strip().lower()
        if not topic_clean or len(topic_clean) < 3:
            return
        with self._connect() as conn:
            row = conn.execute(
                "SELECT weight, notes FROM interests WHERE topic = ?",
                (topic_clean,),
            ).fetchone()
            if row:
                new_weight = max(0.1, round(row["weight"] + delta, 2))
                merged_notes = note if note else row["notes"]
                conn.execute(
                    "UPDATE interests SET weight = ?, notes = ?, updated_at = ? WHERE topic = ?",
                    (new_weight, merged_notes, self._now(), topic_clean),
                )
            else:
                conn.execute(
                    "INSERT INTO interests (topic, weight, notes, updated_at) VALUES (?, ?, ?, ?)",
                    (topic_clean, max(0.5, round(delta, 2)), note, self._now()),
                )

    def get_top_interests(self, limit: int = 12) -> List[Dict[str, object]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT topic, weight, notes, updated_at FROM interests ORDER BY weight DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    # ---------- Fila de Dúvidas / Ideias Plantadas ----------
    def add_question(self, question: str, origin: str = "autonomo") -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO pending_questions (question, origin, resolved, created_at) VALUES (?, ?, 0, ?)",
                (question.strip(), origin, self._now()),
            )

    def pop_next_question(self) -> Optional[Tuple[int, str, str]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id, question, origin FROM pending_questions WHERE resolved = 0 ORDER BY id ASC LIMIT 1"
            ).fetchone()
            if not row:
                return None
            conn.execute("UPDATE pending_questions SET resolved = 1 WHERE id = ?", (row["id"],))
            return row["id"], row["question"], row["origin"]

    # ---------- Histórico de Chat ----------
    def add_chat(self, sender: str, message: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO chat_history (sender, message, created_at) VALUES (?, ?, ?)",
                (sender, message.strip(), self._now()),
            )

    def get_chat_history(self, limit: int = 50) -> List[Dict[str, str]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT sender, message, created_at FROM chat_history ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return list(reversed([dict(r) for r in rows]))
