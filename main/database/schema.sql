CREATE TABLE IF NOT EXISTS students (
    student_id TEXT PRIMARY KEY,
    name       TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS attendance (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT NOT NULL REFERENCES students(student_id),
    day        TEXT NOT NULL,
    time       TEXT NOT NULL,
    source     TEXT NOT NULL DEFAULT 'camera' CHECK (source IN ('camera', 'manual')),
    UNIQUE (student_id, day)
);
CREATE INDEX IF NOT EXISTS idx_attendance_day ON attendance(day);

CREATE TABLE IF NOT EXISTS exams (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    title            TEXT NOT NULL,
    status           TEXT NOT NULL DEFAULT 'draft'
                     CHECK (status IN ('draft', 'published', 'closed')),
    duration_minutes INTEGER NOT NULL CHECK (duration_minutes > 0),
    max_attempts     INTEGER NOT NULL CHECK (max_attempts > 0),
    source           TEXT NOT NULL CHECK (source IN ('manual', 'ai', 'upload')),
    created_at       TEXT NOT NULL,
    published_at     TEXT,
    closed_at        TEXT
);

CREATE TABLE IF NOT EXISTS exam_topics (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    exam_id INTEGER NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
    name    TEXT NOT NULL,
    UNIQUE (exam_id, name)
);

CREATE TABLE IF NOT EXISTS exam_caps (
    exam_id        INTEGER NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
    attempt_number INTEGER NOT NULL CHECK (attempt_number > 0),
    cap            INTEGER NOT NULL CHECK (cap BETWEEN 0 AND 100),
    PRIMARY KEY (exam_id, attempt_number)
);

CREATE TABLE IF NOT EXISTS exam_tutorials (
    exam_id     INTEGER NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
    tutorial_id TEXT NOT NULL,
    PRIMARY KEY (exam_id, tutorial_id)
);

CREATE TABLE IF NOT EXISTS questions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    exam_id      INTEGER NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
    topic_id     INTEGER NOT NULL REFERENCES exam_topics(id),
    position     INTEGER NOT NULL,
    type         TEXT NOT NULL CHECK (type IN ('essay', 'choice')),
    text         TEXT NOT NULL,
    options_json TEXT,
    answer       TEXT
);

CREATE TABLE IF NOT EXISTS points (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    position    INTEGER NOT NULL,
    text        TEXT NOT NULL,
    marks       INTEGER NOT NULL CHECK (marks > 0),
    hint        TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS attempts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    exam_id      INTEGER NOT NULL REFERENCES exams(id),
    student_id   TEXT NOT NULL REFERENCES students(student_id),
    number       INTEGER NOT NULL,
    started_at   TEXT NOT NULL,
    deadline_at  TEXT NOT NULL,
    submitted_at TEXT,
    percent      REAL,
    cap          INTEGER,
    final        REAL,
    UNIQUE (exam_id, student_id, number)
);
CREATE INDEX IF NOT EXISTS idx_attempts_exam_student ON attempts(exam_id, student_id);

CREATE TABLE IF NOT EXISTS attempt_answers (
    attempt_id  INTEGER NOT NULL REFERENCES attempts(id) ON DELETE CASCADE,
    question_id INTEGER NOT NULL REFERENCES questions(id),
    answer      TEXT NOT NULL DEFAULT '',
    score       INTEGER,
    max         INTEGER,
    feedback    TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (attempt_id, question_id)
);

CREATE TABLE IF NOT EXISTS attempt_points (
    attempt_id INTEGER NOT NULL REFERENCES attempts(id) ON DELETE CASCADE,
    point_id   INTEGER NOT NULL REFERENCES points(id),
    covered    INTEGER NOT NULL CHECK (covered IN (0, 1)),
    PRIMARY KEY (attempt_id, point_id)
);

-- أعلى درجة لكل (امتحان، طالب)
CREATE VIEW IF NOT EXISTS best_scores AS
SELECT exam_id, student_id, MAX(final) AS best, COUNT(*) AS attempts
FROM attempts
WHERE submitted_at IS NOT NULL
GROUP BY exam_id, student_id;

-- المحاولة نفسها اللي جابت أعلى درجة (للتحليلات)
CREATE VIEW IF NOT EXISTS best_attempts AS
SELECT id AS attempt_id, exam_id, student_id, final
FROM (
    SELECT id, exam_id, student_id, final,
           ROW_NUMBER() OVER (
               PARTITION BY exam_id, student_id
               ORDER BY final DESC, number DESC
           ) AS rn
    FROM attempts
    WHERE submitted_at IS NOT NULL AND final IS NOT NULL
)
WHERE rn = 1;