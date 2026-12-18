import json
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from quiz import generator, grader
from server.routers import tutorials
from server import auth

MAIN_DIR = Path(__file__).resolve().parents[2]
QUESTIONS_FILE = MAIN_DIR / "quiz" / "questions.json"
TUTORIAL_FILE = MAIN_DIR / "quiz" / "tutorial.html"
ATTEMPTS_FILE = MAIN_DIR.parent / "attendance files" / "quiz" / "attempts.jsonl"
SETTINGS_FILE = MAIN_DIR / "quiz" / "settings.json"
DEFAULT_SETTINGS = {"penalty_per_attempt": 5, "min_cap": 0}
router = APIRouter(prefix="/quiz")


class Submission(BaseModel):
    student_id: str
    answers: dict[str, str]


class Point(BaseModel):
    text: str
    marks: int = 1
    topic: str = ""


class NewQuestion(BaseModel):
    type: Literal["essay", "choice"]
    section: int
    question: str
    points: Optional[list[Point]] = None     # للمقالي
    options: Optional[dict[str, str]] = None  # للاختيار من متعدد
    answer: Optional[str] = None              # مفتاح الإجابة الصح للاختيار

class GenerateRequest(BaseModel):
    tutorial_id: str
    essay: int = 2
    choice: int = 2

def effective_student(user, requested):
    """اللي معاه quiz:manage بيحل بأي رقم. غيره بيحل برقمه المربوط بحسابه بس."""
    if auth.has(user["permissions"], "quiz:manage"):
        return requested
    if not user["student_id"]:
        raise HTTPException(400, "حسابك مش مربوط برقم طالب، كلم الأدمن")
    return user["student_id"]


def load_questions():
    return json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))


def save_questions(questions):
    # بنكتب في ملف مؤقت الأول عشان الأصلي ميبوظش لو حصل خطأ في النص
    temp = QUESTIONS_FILE.with_suffix(".tmp")
    temp.write_text(json.dumps(questions, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp, QUESTIONS_FILE)


def save_attempt(attempt):
    ATTEMPTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with ATTEMPTS_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(attempt, ensure_ascii=False) + "\n")

def load_settings():
    settings = dict(DEFAULT_SETTINGS)
    if SETTINGS_FILE.exists():
        settings.update(json.loads(SETTINGS_FILE.read_text(encoding="utf-8")))
    return settings


def count_attempts(student_id):
    """عدد المحاولات اللي اتصححت للطالب من بعد آخر تصفير."""
    count = 0
    if ATTEMPTS_FILE.exists():
        for line in ATTEMPTS_FILE.read_text(encoding="utf-8").splitlines():
            attempt = json.loads(line)
            if attempt["student_id"] != student_id:
                continue
            if attempt.get("reset"):
                count = 0
            elif attempt.get("results"):
                count += 1
    return count


def add_final(attempt, number):
    """بتحسب سقف المحاولة والدرجة النهائية وتضيفهم للمحاولة."""
    settings = load_settings()
    score = sum(r["score"] for r in attempt["results"])
    total = sum(r["max"] for r in attempt["results"])
    cap = max(settings["min_cap"], 100 - settings["penalty_per_attempt"] * (number - 1))
    percent = round(score / total * 100, 1) if total else 0
    attempt.update(number=number, cap=cap, percent=percent, final=min(percent, cap))

def for_student(user, attempt):
    """الطالب ميشوفش نص النقط الصح ولا ملاحظة الـ AI. بس اللي معاه quiz:manage بيشوف كل حاجة."""
    if not attempt or not attempt.get("results") or auth.has(user["permissions"], "quiz:manage"):
        return attempt
    hidden = [{k: v for k, v in r.items() if k not in ("missing", "feedback")} for r in attempt["results"]]
    return {**attempt, "results": hidden}

def next_id(questions):
    numbers = [int(q["id"][1:]) for q in questions if q["id"][1:].isdigit()]
    return f"q{max(numbers, default=0) + 1}"


def build_question(data, questions):
    """بتتأكد إن السؤال سليم وبترجعه بالشكل اللي الكويز فاهمه."""
    if not data.question.strip():
        raise HTTPException(400, "نص السؤال فاضي")
    question = {"id": next_id(questions), "type": data.type,
                "section": data.section, "question": data.question.strip()}
    if data.type == "essay":
        points = [p for p in (data.points or []) if p.text.strip()]
        if not points:
            raise HTTPException(400, "السؤال المقالي لازم يكون فيه نقطة واحدة على الأقل")
        if any(p.marks < 1 for p in points):
            raise HTTPException(400, "درجة كل نقطة لازم تكون 1 أو أكتر")
        question["points"] = [{"text": p.text.strip(), "marks": p.marks, "topic": p.topic.strip()} for p in points]
    else:
        options = {k: v.strip() for k, v in (data.options or {}).items() if v.strip()}
        if len(options) < 2:
            raise HTTPException(400, "الاختيار من متعدد لازم يكون فيه اختيارين على الأقل")
        if data.answer not in options:
            raise HTTPException(400, "الإجابة الصح لازم تكون واحدة من الاختيارات")
        question["options"] = options
        question["answer"] = data.answer
    return question


@router.get("/questions")
def get_questions(user=Depends(auth.require("quiz:take"))):
    safe_keys = ("id", "type", "question", "options")
    return [{k: q[k] for k in safe_keys if k in q} for q in load_questions()]


# ===== إدارة الأسئلة (للأدمن بس) =====
@router.get("/manage/questions")
def manage_list(user=Depends(auth.require("quiz:manage"))):
    return load_questions()  # كاملة، بالإجابات والنقط


@router.post("/manage/questions")
def manage_add(data: NewQuestion, user=Depends(auth.require("quiz:manage"))):
    questions = load_questions()
    question = build_question(data, questions)
    questions.append(question)
    save_questions(questions)
    return {"question": question}

@router.put("/manage/questions/{question_id}")
def manage_edit(question_id: str, data: NewQuestion, user=Depends(auth.require("quiz:manage"))):
    questions = load_questions()
    index = next((i for i, q in enumerate(questions) if q["id"] == question_id), None)
    if index is None:
        raise HTTPException(404, "السؤال مش موجود")
    question = build_question(data, questions)
    question["id"] = question_id
    questions[index] = question
    save_questions(questions)
    return {"question": question}

@router.delete("/manage/questions/{question_id}")
def manage_delete(question_id: str, user=Depends(auth.require("quiz:manage"))):
    questions = load_questions()
    left = [q for q in questions if q["id"] != question_id]
    if len(left) == len(questions):
        raise HTTPException(404, "السؤال مش موجود")
    save_questions(left)
    return {"deleted": question_id}

@router.post("/manage/generate")
def manage_generate(data: GenerateRequest, user=Depends(auth.require("quiz:manage"))):
    tutorial = next((t for t in tutorials.load() if t["id"] == data.tutorial_id), None)
    if tutorial is None:
        raise HTTPException(404, "التوتوريال مش موجود")
    if not (0 <= data.essay <= 10 and 0 <= data.choice <= 10 and data.essay + data.choice > 0):
        raise HTTPException(400, "كل نوع من 0 لـ 10، ولازم سؤال واحد على الأقل")
    try:
        questions = load_questions()
        items = generator.generate(tutorial["content"], data.essay, data.choice,
                                   [q["question"] for q in questions])
        if not items:
            raise HTTPException(400, "مفيش أسئلة جديدة في المادة دي، زوّد محتوى التوتوريال")
        added = []
        for item in items:
            question = build_question(NewQuestion(section=tutorial.get("section") or 1, **item), questions)
            questions.append(question)
            added.append(question)
    except HTTPException:
        raise
    except Exception as error:
        logging.exception("quiz generation failed")
        raise HTTPException(502, "التوليد فشل، شوف الترمنال") from error
    save_questions(questions)
    return {"added": added}

class QuizSettings(BaseModel):
    penalty_per_attempt: int = Field(ge=0, le=100)
    min_cap: int = Field(ge=0, le=100)


@router.get("/manage/settings")
def manage_get_settings(user=Depends(auth.require("quiz:manage"))):
    return load_settings()


@router.put("/manage/settings")
def manage_put_settings(data: QuizSettings, user=Depends(auth.require("quiz:manage"))):
    settings = {"penalty_per_attempt": data.penalty_per_attempt, "min_cap": data.min_cap}
    SETTINGS_FILE.write_text(json.dumps(settings, indent=2), encoding="utf-8")
    return settings

@router.post("/manage/reset/{student_id}")
def manage_reset(student_id: str, user=Depends(auth.require("quiz:manage"))):
    save_attempt({"student_id": student_id, "reset": True,
                  "time": datetime.now().isoformat(timespec="seconds")})
    return {"reset": student_id}

@router.get("/tutorial", response_class=HTMLResponse)
def get_tutorial(user=Depends(auth.require("quiz:take"))):
    return TUTORIAL_FILE.read_text(encoding="utf-8")


@router.get("/last")
def last_attempt(student_id: str, user=Depends(auth.require("quiz:take"))):
    student_id = effective_student(user, student_id)
    found = None
    if ATTEMPTS_FILE.exists():
        for line in ATTEMPTS_FILE.read_text(encoding="utf-8").splitlines():
            attempt = json.loads(line)
            if attempt["student_id"] == student_id and attempt.get("results"):
                found = attempt
    return {"attempt": for_student(user, found)}


@router.post("/submit")
def submit(data: Submission, user=Depends(auth.require("quiz:take"))):
    student_id = effective_student(user, data.student_id)
    attempt = {
        "student_id": student_id,
        "time": datetime.now().isoformat(timespec="seconds"),
        "answers": data.answers,
        "results": None,
    }
    try:
        attempt["results"] = [grader.grade(q, data.answers.get(q["id"], "")) for q in load_questions()]
    except Exception as error:
        logging.exception("quiz grading failed")
        save_attempt(attempt)  # الإجابات متضيعش حتى لو التقييم فشل
        raise HTTPException(502, "grading failed") from error
    add_final(attempt, count_attempts(student_id) + 1)
    save_attempt(attempt)
    return {"attempt": for_student(user, attempt)}