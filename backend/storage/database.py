# (Creates a SQLite database file concalls.db to save summaries and skip duplicates.) 
import json
import sqlite3
from pathlib import Path    

# Database Location 
DB_PATH = Path(__file__).resolve().parent.parent / "concalls.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS summaries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dedup_key TEXT UNIQUE NOT NULL,
                company TEXT NOT NULL,
                nse_symbol TEXT,
                scrip_code TEXT,
                call_date TEXT,
                source TEXT,
                source_url TEXT,
                summary_json TEXT NOT NULL,
                markdown_summary TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


def is_already_processed(dedup_key: str) -> bool:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT 1 FROM summaries WHERE dedup_key = ?",
            (dedup_key,),
        ).fetchone()
        return row is not None


def save_summary(dedup_key: str, summary_dict: dict) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO summaries (
                dedup_key, company, nse_symbol, scrip_code,
                call_date, source, source_url, summary_json, markdown_summary
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                dedup_key,
                summary_dict.get("company", ""),
                summary_dict.get("nse_symbol", ""),
                summary_dict.get("scrip_code", ""),
                summary_dict.get("call_date", ""),
                summary_dict.get("source", ""),
                summary_dict.get("source_url", ""),
                json.dumps(summary_dict),
                summary_dict.get("markdown_summary", ""),
            ),
        )


def get_all_summaries() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT summary_json FROM summaries ORDER BY id DESC"
        ).fetchall()
        return [json.loads(row["summary_json"]) for row in rows]