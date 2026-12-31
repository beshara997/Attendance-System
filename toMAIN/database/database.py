"""Project database: students, their face photos and daily attendance."""

import sqlite3
from pathlib import Path

import cv2
import numpy as np

DB_PATH = Path(__file__).resolve().parent / "attendance.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS students (
    id         INTEGER PRIMARY KEY,
    code       TEXT NOT NULL UNIQUE,
    name       TEXT NOT NULL,
    phone      TEXT,
    department TEXT,
    year       INTEGER
);

CREATE TABLE IF NOT EXISTS photos (
    id         INTEGER PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    image      BLOB NOT NULL,
    embedding  BLOB NOT NULL
);

CREATE TABLE IF NOT EXISTS attendance (
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    date       TEXT NOT NULL,
    time       TEXT NOT NULL,
    score      REAL,
    PRIMARY KEY (student_id, date)
);

CREATE TABLE IF NOT EXISTS unknown_faces (
    id        INTEGER PRIMARY KEY,
    date      TEXT NOT NULL,
    time      TEXT NOT NULL,
    image     BLOB NOT NULL,
    embedding BLOB NOT NULL,
    quality   REAL
);

CREATE TABLE IF NOT EXISTS behavior (
    id                INTEGER PRIMARY KEY,
    student_id        INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    session           TEXT NOT NULL,
    phone             INTEGER NOT NULL DEFAULT 0,
    talking           INTEGER NOT NULL DEFAULT 0,
    interaction       INTEGER NOT NULL DEFAULT 0,
    total_phone       INTEGER NOT NULL DEFAULT 0,
    total_talking     INTEGER NOT NULL DEFAULT 0,
    total_interaction INTEGER NOT NULL DEFAULT 0,
    UNIQUE (student_id, session)
);

CREATE TABLE IF NOT EXISTS quiz_questions (
    id           INTEGER PRIMARY KEY,
    type         TEXT NOT NULL CHECK (type IN ('essay', 'code')),
    question     TEXT NOT NULL,
    model_answer TEXT NOT NULL,
    rubric       TEXT NOT NULL,
    test_cases   TEXT,
    max_score    REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS quiz_answers (
    id          INTEGER PRIMARY KEY,
    student_id  INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    question_id INTEGER NOT NULL REFERENCES quiz_questions(id) ON DELETE CASCADE,
    answer      TEXT NOT NULL,
    score       REAL,
    feedback    TEXT,
    UNIQUE (student_id, question_id)
);
"""


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn


def student_exists(conn, code):
    row = conn.execute(
        "SELECT 1 FROM students WHERE code = ?", (code,)
    ).fetchone()
    return row is not None


def add_student(conn, code, name, phone, department, year, photos):
    """photos: list of (frame, embedding)."""
    with conn:
        cursor = conn.execute(
            "INSERT INTO students (code, name, phone, department, year) "
            "VALUES (?, ?, ?, ?, ?)",
            (code, name, phone, department, year),
        )
        student_id = cursor.lastrowid

        for frame, embedding in photos:
            ok, buffer = cv2.imencode(".jpg", frame)
            if not ok:
                raise ValueError("Could not encode the image")

            conn.execute(
                "INSERT INTO photos (student_id, image, embedding) "
                "VALUES (?, ?, ?)",
                (student_id, buffer.tobytes(),
                 np.asarray(embedding, np.float32).tobytes()),
            )


def load_known(conn):
    """Return {student code: [embedding, ...]}."""
    known = {}
    rows = conn.execute(
        "SELECT s.code, p.embedding FROM photos p "
        "JOIN students s ON s.id = p.student_id"
    )
    for code, blob in rows:
        known.setdefault(code, []).append(np.frombuffer(blob, np.float32))
    return known


def mark_attendance(conn, code, score):
    """Record a student once per day."""
    with conn:
        conn.execute(
            "INSERT OR IGNORE INTO attendance (student_id, date, time, score) "
            "SELECT id, date('now', 'localtime'), time('now', 'localtime'), ? "
            "FROM students WHERE code = ?",
            (float(score), code),
        )


def get_present(conn):
    """Codes of the students recorded today."""
    rows = conn.execute(
        "SELECT s.code FROM attendance a "
        "JOIN students s ON s.id = a.student_id "
        "WHERE a.date = date('now', 'localtime')"
    )
    return {code for (code,) in rows}

def add_unknown(conn, face_image, embedding, quality):
    """Save the best picture of an unknown person."""
    ok, buffer = cv2.imencode(".jpg", face_image)
    if not ok:
        raise ValueError("Could not encode the image")

    with conn:
        conn.execute(
            "INSERT INTO unknown_faces (date, time, image, embedding, quality) "
            "VALUES (date('now', 'localtime'), time('now', 'localtime'), ?, ?, ?)",
            (buffer.tobytes(),
             np.asarray(embedding, np.float32).tobytes(),
             float(quality)),
        )


def load_unknown_today(conn):
    """Embeddings of the unknown people already saved today."""
    rows = conn.execute(
        "SELECT embedding FROM unknown_faces "
        "WHERE date = date('now', 'localtime')"
    )
    return [np.frombuffer(blob, np.float32) for (blob,) in rows]

BEHAVIORS = ("phone", "talking", "interaction")


def add_behavior(conn, code, behavior, session):
    """Add 1 to a student's session and total counters."""
    if behavior not in BEHAVIORS:
        raise ValueError(f"behavior must be one of {BEHAVIORS}")

    values = {name: int(name == behavior) for name in BEHAVIORS}
    values["code"] = code
    values["session"] = session

    with conn:
        conn.execute(
            """
            INSERT INTO behavior (student_id, session, phone, talking, interaction,
                                  total_phone, total_talking, total_interaction)
            SELECT s.id, :session, :phone, :talking, :interaction,
                   COALESCE(last.total_phone, 0) + :phone,
                   COALESCE(last.total_talking, 0) + :talking,
                   COALESCE(last.total_interaction, 0) + :interaction
            FROM students s
            LEFT JOIN behavior last ON last.id = (
                SELECT id FROM behavior
                WHERE student_id = s.id AND session < :session
                ORDER BY session DESC LIMIT 1
            )
            WHERE s.code = :code
            ON CONFLICT (student_id, session) DO UPDATE SET
                phone = phone + excluded.phone,
                talking = talking + excluded.talking,
                interaction = interaction + excluded.interaction,
                total_phone = total_phone + excluded.phone,
                total_talking = total_talking + excluded.talking,
                total_interaction = total_interaction + excluded.interaction
            """,
            values,
        )

if __name__ == "__main__":
    connect().close()
    print(f"Database ready: {DB_PATH}")