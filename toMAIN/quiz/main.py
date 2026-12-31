from pathlib import Path

from database.database import connect
from .grader import grade, grade_code
from . import config
ANSWER_FILE = Path(__file__).with_name("answer.py")


def main():
    choice = input("Model (1 = 4b, 2 = 9b) [1]: ").strip()
    config.MODEL_NAME = config.MODELS[1 if choice == "2" else 0]
    print(f"Using {config.MODEL_NAME}")
    
    conn = connect()
    student = conn.execute(
        "SELECT id, name FROM students WHERE code = ?",
        (input("Student code: ").strip(),),
    ).fetchone()
    if student is None:
        print("Student not found")
        return

    student_id, name = student
    print(f"Welcome {name}")

    questions = conn.execute(
        "SELECT id, type, question, max_score FROM quiz_questions ORDER BY id"
    ).fetchall()

    for question_id, kind, question, max_score in questions:
        print(f"\n{question}")
        if kind == "code":
            ANSWER_FILE.write_text("")
            input(f"Write your code in {ANSWER_FILE.name}, save, then press Enter")
            answer = ANSWER_FILE.read_text()
            result = grade_code(question_id, answer)
        else:
            answer = input("> ")
            result = grade(question_id, answer)

        score = max(0, min(float(result["score"]), max_score))
        score = round(score, 2)
        with conn:
            conn.execute(
                "INSERT OR REPLACE INTO quiz_answers "
                "(student_id, question_id, answer, score, feedback) "
                "VALUES (?, ?, ?, ?, ?)",
                (student_id, question_id, answer, score, result["feedback"]),
            )
        print(f"Score: {score}/{max_score}\n{result['feedback']}")

    conn.close()


if __name__ == "__main__":
    main()