import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from config import DB_FILE

SCHEMA_FILE = Path(__file__).resolve().parent / "schema.sql"


def connect():
    Path(DB_FILE).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_FILE, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")   # الربط بين الجداول (مقفول افتراضيًا)
    conn.execute("PRAGMA journal_mode = WAL")  # الكاميرا والسيرفر يشتغلوا مع بعض
    return conn


@contextmanager
def session():
    """اتصال بيعمل commit لو نجح، وrollback لو حصل خطأ، وبيتقفل في الآخر."""
    conn = connect()
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init():
    with session() as conn:
        conn.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))


def today():
    return datetime.now().strftime("%Y-%m-%d")


# ===== الطلاب =====
def ensure_student(conn, student_id, name="", overwrite=True):
    if overwrite:
        conn.execute(
            "INSERT INTO students (student_id, name) VALUES (?, ?) "
            "ON CONFLICT(student_id) DO UPDATE SET name = excluded.name "
            "WHERE excluded.name <> ''",
            (student_id, name),
        )
    else:
        conn.execute("INSERT OR IGNORE INTO students (student_id, name) VALUES (?, ?)",
                     (student_id, name))


# ===== الحضور =====
def mark_present(student_id, day, time_, source="camera"):
    """بترجع True لو اتسجل دلوقتي، وFalse لو كان متسجل قبل كده."""
    with session() as conn:
        cur = conn.execute(
            "INSERT OR IGNORE INTO attendance (student_id, day, time, source) VALUES (?, ?, ?, ?)",
            (student_id, day, time_, source),
        )
        return cur.rowcount == 1


def present_ids(day):
    with session() as conn:
        rows = conn.execute("SELECT student_id FROM attendance WHERE day = ?", (day,)).fetchall()
    return {r["student_id"] for r in rows}


def is_present(student_id, day=None):
    with session() as conn:
        row = conn.execute("SELECT 1 FROM attendance WHERE student_id = ? AND day = ?",
                           (student_id, day or today())).fetchone()
    return row is not None


def is_present_today(student_id):
    return is_present(student_id)


if __name__ == "__main__":
    init()
    with session() as conn:
        rows = conn.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type IN ('table', 'view') AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
    print(DB_FILE)
    print(len(rows), [r["name"] for r in rows])