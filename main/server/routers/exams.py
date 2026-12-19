from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from database import db
from server import auth
from quiz import grader
router = APIRouter(prefix="/exams")


class NewExam(BaseModel):
    title: str = Field(min_length=1)
    duration_minutes: int = Field(gt=0)
    max_attempts: int = Field(gt=0)
    caps: list[int]                      # سقف كل محاولة بالترتيب
    topics: list[str] = Field(min_length=1)
    tutorial_ids: list[str] = []


@router.post("")
def create_exam(data: NewExam, user=Depends(auth.require("quiz:manage"))):
    if len(data.caps) != data.max_attempts:
        raise HTTPException(400, "لازم سقف لكل محاولة بالظبط")
    if any(not 0 <= c <= 100 for c in data.caps):
        raise HTTPException(400, "السقف من 0 لـ 100")
    topics = list(dict.fromkeys(t.strip() for t in data.topics if t.strip()))
    if not topics:
        raise HTTPException(400, "لازم موضوع واحد على الأقل")
    with db.session() as conn:
        cur = conn.execute(
            "INSERT INTO exams (title, duration_minutes, max_attempts, source, created_at) "
            "VALUES (?, ?, ?, 'manual', ?)",
            (data.title.strip(), data.duration_minutes, data.max_attempts,
             datetime.now().isoformat(timespec="seconds")),
        )
        exam_id = cur.lastrowid
        conn.executemany("INSERT INTO exam_caps (exam_id, attempt_number, cap) VALUES (?, ?, ?)",
                         [(exam_id, i, c) for i, c in enumerate(data.caps, start=1)])
        conn.executemany("INSERT INTO exam_topics (exam_id, name) VALUES (?, ?)",
                         [(exam_id, t) for t in topics])
        conn.executemany("INSERT OR IGNORE INTO exam_tutorials (exam_id, tutorial_id) VALUES (?, ?)",
                         [(exam_id, t) for t in data.tutorial_ids])
        return {"id": exam_id}


@router.get("")
def list_exams(user=Depends(auth.require("quiz:manage"))):
    with db.session() as conn:
        rows = conn.execute(
            "SELECT id, title, status, duration_minutes, max_attempts FROM exams ORDER BY id DESC"
        ).fetchall()
    return [dict(r) for r in rows]


@router.get("/{exam_id}")
def get_exam(exam_id: int, user=Depends(auth.require("quiz:manage"))):
    with db.session() as conn:
        exam = conn.execute("SELECT * FROM exams WHERE id = ?", (exam_id,)).fetchone()
        if exam is None:
            raise HTTPException(404, "الامتحان مش موجود")
        caps = conn.execute("SELECT attempt_number, cap FROM exam_caps WHERE exam_id = ? "
                            "ORDER BY attempt_number", (exam_id,)).fetchall()
        topics = conn.execute("SELECT id, name FROM exam_topics WHERE exam_id = ? ORDER BY id",
                              (exam_id,)).fetchall()
        tutorials = conn.execute("SELECT tutorial_id FROM exam_tutorials WHERE exam_id = ?",
                                 (exam_id,)).fetchall()
    return {**dict(exam), "caps": [dict(c) for c in caps], "topics": [dict(t) for t in topics],
            "tutorial_ids": [t["tutorial_id"] for t in tutorials]}


import json
from typing import Literal, Optional


class NewPoint(BaseModel):
    text: str = Field(min_length=1)
    marks: int = Field(default=1, ge=1)
    hint: str = ""


class NewQuestion(BaseModel):
    type: Literal["essay", "choice"]
    topic_id: int
    text: str = Field(min_length=1)
    points: Optional[list[NewPoint]] = None      # للمقالي
    options: Optional[dict[str, str]] = None     # للاختيار من متعدد
    answer: Optional[str] = None                 # مفتاح الإجابة الصح


def check_question(conn, exam_id, data):
    exam = conn.execute("SELECT status FROM exams WHERE id = ?", (exam_id,)).fetchone()
    if exam is None:
        raise HTTPException(404, "الامتحان مش موجود")
    if exam["status"] != "draft":
        raise HTTPException(400, "الامتحان اتنشر، مفيش تعديل")
    topic = conn.execute("SELECT 1 FROM exam_topics WHERE id = ? AND exam_id = ?",
                         (data.topic_id, exam_id)).fetchone()
    if topic is None:
        raise HTTPException(400, "الموضوع مش تابع للامتحان ده")
    if data.type == "essay":
        points = [p for p in (data.points or []) if p.text.strip()]
        if not points:
            raise HTTPException(400, "السؤال المقالي لازم فيه نقطة واحدة على الأقل")
        return None, points
    options = {k: v.strip() for k, v in (data.options or {}).items() if v.strip()}
    if len(options) < 2:
        raise HTTPException(400, "الاختيار من متعدد لازم فيه اختيارين على الأقل")
    if data.answer not in options:
        raise HTTPException(400, "الإجابة الصح لازم تكون واحدة من الاختيارات")
    return options, []


def write_question(conn, exam_id, data, question_id=None):
    options, points = check_question(conn, exam_id, data)
    options_json = json.dumps(options, ensure_ascii=False) if options else None
    answer = data.answer if data.type == "choice" else None
    if question_id is None:
        position = conn.execute("SELECT COALESCE(MAX(position), 0) + 1 FROM questions "
                                "WHERE exam_id = ?", (exam_id,)).fetchone()[0]
        cur = conn.execute(
            "INSERT INTO questions (exam_id, topic_id, position, type, text, options_json, answer) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (exam_id, data.topic_id, position, data.type, data.text.strip(), options_json, answer))
        question_id = cur.lastrowid
    else:
        cur = conn.execute(
            "UPDATE questions SET topic_id = ?, type = ?, text = ?, options_json = ?, answer = ? "
            "WHERE id = ? AND exam_id = ?",
            (data.topic_id, data.type, data.text.strip(), options_json, answer, question_id, exam_id))
        if cur.rowcount == 0:
            raise HTTPException(404, "السؤال مش موجود")
        conn.execute("DELETE FROM points WHERE question_id = ?", (question_id,))
    conn.executemany(
        "INSERT INTO points (question_id, position, text, marks, hint) VALUES (?, ?, ?, ?, ?)",
        [(question_id, i, p.text.strip(), p.marks, p.hint.strip()) for i, p in enumerate(points, start=1)])
    return question_id


@router.post("/{exam_id}/questions")
def add_question(exam_id: int, data: NewQuestion, user=Depends(auth.require("quiz:manage"))):
    with db.session() as conn:
        return {"id": write_question(conn, exam_id, data)}


@router.put("/{exam_id}/questions/{question_id}")
def edit_question(exam_id: int, question_id: int, data: NewQuestion,
                  user=Depends(auth.require("quiz:manage"))):
    with db.session() as conn:
        return {"id": write_question(conn, exam_id, data, question_id)}


@router.delete("/{exam_id}/questions/{question_id}")
def delete_question(exam_id: int, question_id: int, user=Depends(auth.require("quiz:manage"))):
    with db.session() as conn:
        exam = conn.execute("SELECT status FROM exams WHERE id = ?", (exam_id,)).fetchone()
        if exam is None:
            raise HTTPException(404, "الامتحان مش موجود")
        if exam["status"] != "draft":
            raise HTTPException(400, "الامتحان اتنشر، مفيش مسح")
        cur = conn.execute("DELETE FROM questions WHERE id = ? AND exam_id = ?", (question_id, exam_id))
        if cur.rowcount == 0:
            raise HTTPException(404, "السؤال مش موجود")
    return {"deleted": question_id}


@router.get("/{exam_id}/questions")
def list_questions(exam_id: int, user=Depends(auth.require("quiz:manage"))):
    with db.session() as conn:
        questions = conn.execute("SELECT * FROM questions WHERE exam_id = ? ORDER BY position",
                                 (exam_id,)).fetchall()
        result = []
        for q in questions:
            points = conn.execute("SELECT id, text, marks, hint FROM points WHERE question_id = ? "
                                  "ORDER BY position", (q["id"],)).fetchall()
            item = dict(q)
            item["options"] = json.loads(item.pop("options_json")) if q["options_json"] else None
            item["points"] = [dict(p) for p in points]
            result.append(item)
    return result


@router.post("/{exam_id}/publish")
def publish_exam(exam_id: int, user=Depends(auth.require("quiz:manage"))):
    with db.session() as conn:
        exam = conn.execute("SELECT status, max_attempts FROM exams WHERE id = ?",
                            (exam_id,)).fetchone()
        if exam is None:
            raise HTTPException(404, "الامتحان مش موجود")
        if exam["status"] != "draft":
            raise HTTPException(400, "الامتحان منشور أو مقفول بالفعل")
        count = conn.execute("SELECT COUNT(*) FROM questions WHERE exam_id = ?",
                             (exam_id,)).fetchone()[0]
        if count == 0:
            raise HTTPException(400, "مفيش أي سؤال في الامتحان")
        caps = conn.execute("SELECT COUNT(*) FROM exam_caps WHERE exam_id = ?",
                            (exam_id,)).fetchone()[0]
        if caps != exam["max_attempts"]:
            raise HTTPException(400, "كل محاولة لازم يكون لها سقف")
        conn.execute("UPDATE exams SET status = 'published', published_at = ? WHERE id = ?",
                     (datetime.now().isoformat(timespec="seconds"), exam_id))
    return {"status": "published"}


@router.post("/{exam_id}/close")
def close_exam(exam_id: int, user=Depends(auth.require("quiz:manage"))):
    with db.session() as conn:
        exam = conn.execute("SELECT status FROM exams WHERE id = ?", (exam_id,)).fetchone()
        if exam is None:
            raise HTTPException(404, "الامتحان مش موجود")
        if exam["status"] != "published":
            raise HTTPException(400, "الامتحان لازم يكون منشور الأول")
        conn.execute("UPDATE exams SET status = 'closed', closed_at = ? WHERE id = ?",
                     (datetime.now().isoformat(timespec="seconds"), exam_id))
    return {"status": "closed"}


from datetime import timedelta


@router.get("/open/list")
def open_exams(user=Depends(auth.require("quiz:take"))):
    with db.session() as conn:
        rows = conn.execute("SELECT id, title, duration_minutes, max_attempts FROM exams "
                            "WHERE status = 'published' ORDER BY id DESC").fetchall()
    return [dict(r) for r in rows]


@router.post("/{exam_id}/start")
def start_attempt(exam_id: int, student_id: str = "", user=Depends(auth.require("quiz:take"))):
    if auth.has(user["permissions"], "quiz:manage"):
        sid = student_id
    else:
        sid = user["student_id"]
    if not sid:
        raise HTTPException(400, "حسابك مش مربوط برقم طالب، كلم الأدمن")
    if not db.is_present_today(sid):
        raise HTTPException(403, "لازم تكون حاضر النهارده عشان تدخل الامتحان")
    with db.session() as conn:
        exam = conn.execute("SELECT status, duration_minutes, max_attempts FROM exams WHERE id = ?",
                            (exam_id,)).fetchone()
        if exam is None:
            raise HTTPException(404, "الامتحان مش موجود")
        if exam["status"] != "published":
            raise HTTPException(400, "الامتحان مش مفتوح")
        used = conn.execute("SELECT COUNT(*) FROM attempts WHERE exam_id = ? AND student_id = ?",
                            (exam_id, sid)).fetchone()[0]
        if used >= exam["max_attempts"]:
            raise HTTPException(400, "المحاولات خلصت")
        now = datetime.now()
        deadline = now + timedelta(minutes=exam["duration_minutes"])
        cur = conn.execute(
            "INSERT INTO attempts (exam_id, student_id, number, started_at, deadline_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (exam_id, sid, used + 1, now.isoformat(timespec="seconds"),
             deadline.isoformat(timespec="seconds")))
        return {"attempt_id": cur.lastrowid, "number": used + 1,
                "deadline_at": deadline.isoformat(timespec="seconds")}


class Submission(BaseModel):
    answers: dict[str, str] = {}      # رقم السؤال -> إجابة الطالب
    password: str = ""


@router.post("/attempts/{attempt_id}/submit")
def submit_attempt(attempt_id: int, data: Submission, user=Depends(auth.require("quiz:take"))):
    stored = auth.load_users().get(user["username"], {}).get("password", "")
    if not auth.verify_password(data.password, stored):
        raise HTTPException(400, "كلمة السر غلط")
    with db.session() as conn:
        attempt = conn.execute("SELECT * FROM attempts WHERE id = ?", (attempt_id,)).fetchone()
        if attempt is None:
            raise HTTPException(404, "المحاولة مش موجودة")
        if not auth.has(user["permissions"], "quiz:manage") and attempt["student_id"] != user["student_id"]:
            raise HTTPException(403, "المحاولة دي مش بتاعتك")
        if attempt["submitted_at"]:
            raise HTTPException(400, "المحاولة اتسلمت قبل كده")
        now = datetime.now()
        if now > datetime.fromisoformat(attempt["deadline_at"]) + timedelta(seconds=5):
            raise HTTPException(400, "الوقت خلص")
        exam = conn.execute("SELECT status FROM exams WHERE id = ?", (attempt["exam_id"],)).fetchone()
        if exam["status"] != "published":
            raise HTTPException(400, "الامتحان اتقفل")
        cap = conn.execute("SELECT cap FROM exam_caps WHERE exam_id = ? AND attempt_number = ?",
                           (attempt["exam_id"], attempt["number"])).fetchone()["cap"]

        graded = []
        total_score = total_max = 0
        try:
            for q in conn.execute("SELECT * FROM questions WHERE exam_id = ? ORDER BY position",
                                  (attempt["exam_id"],)).fetchall():
                pts = conn.execute("SELECT id, text, marks, hint FROM points WHERE question_id = ? "
                                   "ORDER BY position", (q["id"],)).fetchall()
                item = {"id": q["id"], "question": q["text"], "section": q["topic_id"],
                        "type": q["type"], "answer": q["answer"],
                        "points": [{"text": p["text"], "marks": p["marks"], "topic": p["hint"]} for p in pts]}
                answer = data.answers.get(str(q["id"]), "")
                result = grader.grade(item, answer)
                graded.append((q, pts, answer, result))
                total_score += result["score"]
                total_max += result["max"]
        except Exception as error:
            import logging; logging.exception("grading failed")
            raise HTTPException(502, "التصحيح فشل، شوف التيرمنال") from error

        for q, pts, answer, result in graded:
            conn.execute(
                "INSERT INTO attempt_answers (attempt_id, question_id, answer, score, max, feedback) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (attempt_id, q["id"], answer, result["score"], result["max"], result["feedback"]))
            if q["type"] == "essay":
                missing = list(result["missing"])
                for p in pts:
                    covered = 1
                    if p["text"] in missing:
                        missing.remove(p["text"])
                        covered = 0
                    conn.execute("INSERT INTO attempt_points (attempt_id, point_id, covered) VALUES (?, ?, ?)",
                                 (attempt_id, p["id"], covered))

        percent = round(total_score / total_max * 100, 1) if total_max else 0
        final = min(percent, cap)
        conn.execute("UPDATE attempts SET submitted_at = ?, percent = ?, cap = ?, final = ? WHERE id = ?",
                     (now.isoformat(timespec="seconds"), percent, cap, final, attempt_id))
    return {"number": attempt["number"], "percent": percent, "cap": cap, "final": final}


@router.get("/{exam_id}/scores")
def exam_scores(exam_id: int, user=Depends(auth.require("quiz:manage"))):
    with db.session() as conn:
        rows = conn.execute(
            "SELECT s.student_id AS id, s.name, b.best, b.attempts FROM best_scores b "
            "JOIN students s ON s.student_id = b.student_id "
            "WHERE b.exam_id = ? ORDER BY b.best DESC", (exam_id,)).fetchall()
    return [dict(r) for r in rows]


@router.get("/attempts/{attempt_id}/result")
def attempt_result(attempt_id: int, user=Depends(auth.require("quiz:take"))):
    with db.session() as conn:
        attempt = conn.execute("SELECT * FROM attempts WHERE id = ?", (attempt_id,)).fetchone()
        if attempt is None:
            raise HTTPException(404, "المحاولة مش موجودة")
        if not auth.has(user["permissions"], "quiz:manage") and attempt["student_id"] != user["student_id"]:
            raise HTTPException(403, "المحاولة دي مش بتاعتك")
        if not attempt["submitted_at"]:
            raise HTTPException(400, "المحاولة لسه ما اتسلمتش")
        answers = conn.execute("SELECT question_id, answer FROM attempt_answers WHERE attempt_id = ?",
                               (attempt_id,)).fetchall()
        weak = conn.execute(
            "SELECT p.question_id, COALESCE(NULLIF(p.hint, ''), 'النقطة رقم ' || p.position) AS hint "
            "FROM attempt_points ap JOIN points p ON p.id = ap.point_id "
            "JOIN questions q ON q.id = p.question_id "
            "WHERE ap.attempt_id = ? AND ap.covered = 0 ORDER BY q.position, p.position",
            (attempt_id,)).fetchall()
        wrong_choice = conn.execute(
            "SELECT a.question_id FROM attempt_answers a JOIN questions q ON q.id = a.question_id "
            "WHERE a.attempt_id = ? AND q.type = 'choice' AND a.score = 0", (attempt_id,)).fetchall()
    hints = [{"question_id": w["question_id"], "hint": w["hint"]} for w in weak]
    hints += [{"question_id": c["question_id"], "hint": "الإجابة اللي اخترتها مش صح"} for c in wrong_choice]
    return {"number": attempt["number"], "percent": attempt["percent"], "cap": attempt["cap"],
            "final": attempt["final"], "weak": hints,
            "answers": {str(a["question_id"]): a["answer"] for a in answers}}


@router.get("/attempts/{attempt_id}/questions")
def attempt_questions(attempt_id: int, user=Depends(auth.require("quiz:take"))):
    with db.session() as conn:
        attempt = conn.execute("SELECT * FROM attempts WHERE id = ?", (attempt_id,)).fetchone()
        if attempt is None:
            raise HTTPException(404, "المحاولة مش موجودة")
        if not auth.has(user["permissions"], "quiz:manage") and attempt["student_id"] != user["student_id"]:
            raise HTTPException(403, "المحاولة دي مش بتاعتك")
        if attempt["submitted_at"]:
            raise HTTPException(400, "المحاولة اتسلمت قبل كده")
        if datetime.now() > datetime.fromisoformat(attempt["deadline_at"]) + timedelta(seconds=5):
            raise HTTPException(400, "الوقت خلص")
        rows = conn.execute("SELECT id, type, text, options_json FROM questions "
                            "WHERE exam_id = ? ORDER BY position", (attempt["exam_id"],)).fetchall()
    return {"deadline_at": attempt["deadline_at"],
            "questions": [{"id": r["id"], "type": r["type"], "text": r["text"],
                           "options": json.loads(r["options_json"]) if r["options_json"] else None}
                          for r in rows]}