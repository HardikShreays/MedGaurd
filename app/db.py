import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from dotenv import load_dotenv

from .catalog import MEDICINES

BACKEND = Path(__file__).resolve().parent.parent
ROOT = BACKEND.parent
load_dotenv(ROOT / ".env")
load_dotenv(BACKEND / ".env")

SCHEMA = "\n".join(
    p.read_text()
    for p in sorted((BACKEND / "migrations").glob("*.sql"))
)


def db_path() -> Path:
    url = os.getenv("DATABASE_URL", "sqlite:///./medguard.db")
    if not url.startswith("sqlite:///"):
        raise RuntimeError("ponytail: sqlite only — postgres when DATABASE_URL is postgresql://")
    raw = url[len("sqlite:///"):]
    p = Path(raw)
    return p if p.is_absolute() else BACKEND / raw.lstrip("./")


@contextmanager
def get_conn():
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init() -> None:
    with get_conn() as conn:
        conn.executescript(SCHEMA)
        n = conn.execute("SELECT COUNT(*) FROM medicines").fetchone()[0]
        if not n:
            for m in MEDICINES:
                conn.execute(
                    "INSERT INTO medicines (generic_name, brands, category) VALUES (?, ?, ?)",
                    (m["generic_name"], json.dumps(m["brands"]), m["category"]),
                )
        from .alerts import seed_demo_watchlist

        seed_demo_watchlist(conn)


def load_medicines(conn) -> list[sqlite3.Row]:
    return list(conn.execute("SELECT * FROM medicines"))
