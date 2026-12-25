"""Project database: students are the core, each feature adds its own tables."""

import re
import sqlite3
from pathlib import Path

# toDATA/database/database.py -> parents[2] is the project folder
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASET_DIR = PROJECT_ROOT / "dataset"
DB_PATH = Path(__file__).resolve().parent / "attendance.db"

# ---------- core ----------
CORE = """
CREATE TABLE IF NOT EXISTS students (
    id         INTEGER PRIMARY KEY,
    code       TEXT NOT NULL UNIQUE,
    name       TEXT NOT NULL,
    phone      TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
"""

# ---------- face recognition ----------
RECOGNITION = """
CREATE TABLE IF NOT EXISTS photos (
    id         INTEGER PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    path       TEXT NOT NULL UNIQUE,
    spot       INTEGER,
    pose       TEXT
);
"""

# ---------- attendance ----------
ATTENDANCE = """
CREATE TABLE IF NOT EXISTS lectures (
    id    INTEGER PRIMARY KEY,
    title TEXT NOT NULL DEFAULT 'General',
    date  TEXT NOT NULL,
    UNIQUE (title, date)
);

CREATE TABLE IF NOT EXISTS attendance (
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    lecture_id INTEGER NOT NULL REFERENCES lectures(id) ON DELETE CASCADE,
    time       TEXT NOT NULL,
    score      REAL,
    PRIMARY KEY (student_id, lecture_id)
);
"""

# add the tables of a new feature here
SCHEMAS = [CORE, RECOGNITION, ATTENDANCE]


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_tables(conn):
    for schema in SCHEMAS:
        conn.executescript(schema)


def import_dataset(conn):
    """Add every student folder and its images (safe to run again)."""
    for folder in sorted(DATASET_DIR.iterdir()):
        if not folder.is_dir():
            continue

        code = folder.name
        name = code.split("_", 1)[-1]  # 001_beshara -> beshara
        conn.execute(
            "INSERT OR IGNORE INTO students (code, name) VALUES (?, ?)",
            (code, name),
        )
        student_id = conn.execute(
            "SELECT id FROM students WHERE code = ?", (code,)
        ).fetchone()[0]

        for image in sorted(folder.iterdir()):
            if image.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
                continue

            # p1_front.jpg -> spot 1, front
            match = re.fullmatch(r"p(\d+)_(front|right|left)", image.stem)
            spot, pose = (int(match[1]), match[2]) if match else (None, None)

            conn.execute(
                "INSERT OR IGNORE INTO photos (student_id, path, spot, pose) "
                "VALUES (?, ?, ?, ?)",
                (student_id, str(image.relative_to(PROJECT_ROOT)), spot, pose),
            )


def mark_attendance(conn, code, score, title="General"):
    """Record a student once per lecture per day."""
    with conn:
        today = conn.execute("SELECT date('now', 'localtime')").fetchone()[0]
        conn.execute(
            "INSERT OR IGNORE INTO lectures (title, date) VALUES (?, ?)",
            (title, today),
        )
        lecture_id = conn.execute(
            "SELECT id FROM lectures WHERE title = ? AND date = ?",
            (title, today),
        ).fetchone()[0]
        conn.execute(
            "INSERT OR IGNORE INTO attendance (student_id, lecture_id, time, score) "
            "SELECT id, ?, time('now', 'localtime'), ? FROM students WHERE code = ?",
            (lecture_id, float(score), code),
        )


def get_present(conn, title="General"):
    """Codes of the students already recorded in today's lecture."""
    rows = conn.execute(
        "SELECT s.code FROM attendance a "
        "JOIN students s ON s.id = a.student_id "
        "JOIN lectures l ON l.id = a.lecture_id "
        "WHERE l.title = ? AND l.date = date('now', 'localtime')",
        (title,),
    )
    return {code for (code,) in rows}


def main():
    conn = connect()
    try:
        create_tables(conn)
        with conn:  # commits if everything succeeds
            import_dataset(conn)

        present = get_present(conn)
        for code, name in conn.execute(
            "SELECT code, name FROM students ORDER BY code"
        ):
            status = "Present" if code in present else "Absent"
            print(f"{code:<15} {name:<12} {status}")

        print(f"Database: {DB_PATH}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()