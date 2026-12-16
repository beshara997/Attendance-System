import json
import time
from datetime import datetime
from pathlib import Path

import grader
import llm

QUIZ_DIR = Path(__file__).resolve().parent
RUNS_DIR = QUIZ_DIR / "eval_runs"


def load(name):
    return json.loads((QUIZ_DIR / name).read_text(encoding="utf-8"))


def main():
    question = next(q for q in load("eval_sample.json") if q["type"] == "essay")
    question["points"] = [{"text": text, "marks": 1} for text in question["points"]]
    answers = load("eval_answers.json")
    points_count = len(question["points"])
    backend = llm.get_backend()

    exact = hits = extra = missed = errors = 0
    rows = []
    start = time.time()

    for number, item in enumerate(answers, 1):
        if number > 1:
            time.sleep(7)
        try:
            reply = grader.ask_llm(question, item["answer"])
        except Exception as error:
            errors += 1
            rows.append({"n": number, "error": str(error)})
            print(f"#{number} خطأ: {error}")
            continue

        predicted = {p["id"] for p in reply["points"] if p["covered"]}
        expected = set(item["covered"])

        hits += points_count - len(predicted ^ expected)
        extra += len(predicted - expected)
        missed += len(expected - predicted)
        rows.append({
            "n": number,
            "expected": sorted(expected),
            "predicted": sorted(predicted),
            "feedback": reply["feedback"],
        })

        if predicted == expected:
            exact += 1
        else:
            print(f"#{number} متوقع {sorted(expected)} | الموديل {sorted(predicted)}")
            print("   ", item["answer"][:70])

    total = len(answers)
    summary = {
        "backend": backend["name"],
        "model": backend["model"],
        "exact": exact,
        "answers": total,
        "points_correct": hits,
        "points_total": total * points_count,
        "extra": extra,
        "missed": missed,
        "errors": errors,
        "seconds_per_answer": round((time.time() - start) / total, 1),
    }

    print()
    for key, value in summary.items():
        print(f"{key}: {value}")

    RUNS_DIR.mkdir(exist_ok=True)
    path = RUNS_DIR / f"{backend['name']}_{datetime.now():%Y%m%d_%H%M%S}.json"
    report = {"summary": summary, "system_prompt": grader.SYSTEM, "rows": rows}
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("اتحفظت في:", path)


if __name__ == "__main__":
    main()