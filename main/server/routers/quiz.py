import json
import logging
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from quiz import grader

MAIN_DIR = Path(__file__).resolve().parents[2]
QUESTIONS_FILE = MAIN_DIR / "quiz" / "questions.json"
TUTORIAL_FILE = MAIN_DIR / "quiz" / "tutorial.html"
ATTEMPTS_FILE = MAIN_DIR.parent / "attendance files" / "quiz" / "attempts.jsonl"

router = APIRouter(prefix="/quiz")


class Submission(BaseModel):
    student_id: str
    answers: dict[str, str]


def load_questions():
    return json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))


def save_attempt(attempt):
    ATTEMPTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with ATTEMPTS_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(attempt, ensure_ascii=False) + "\n")


@router.get("/questions")
def get_questions():
    safe_keys = ("id", "type", "question", "options")
    return [{k: q[k] for k in safe_keys if k in q} for q in load_questions()]


@router.get("/tutorial", response_class=HTMLResponse)
def get_tutorial():
    return TUTORIAL_FILE.read_text(encoding="utf-8")


@router.get("/last")
def last_attempt(student_id: str):
    found = None
    if ATTEMPTS_FILE.exists():
        for line in ATTEMPTS_FILE.read_text(encoding="utf-8").splitlines():
            attempt = json.loads(line)
            if attempt["student_id"] == student_id and attempt.get("results"):
                found = attempt
    return {"attempt": found}


@router.post("/submit")
def submit(data: Submission):
    attempt = {
        "student_id": data.student_id,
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
    save_attempt(attempt)
    return {"attempt": attempt}
