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


if __name__ == "__main__":
    connect().close()
    print(f"Database ready: {DB_PATH}")