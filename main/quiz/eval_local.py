import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from try_local import ask

QUIZ_DIR = Path(__file__).resolve().parent


def main():
    questions = json.loads((QUIZ_DIR / "eval_sample.json").read_text(encoding="utf-8"))
    essay = next(q for q in questions if q["type"] == "essay")
    answers = json.loads((QUIZ_DIR / "eval_answers.json").read_text(encoding="utf-8"))

    exact = 0
    point_hits = 0
    total_points = len(essay["points"]) * len(answers)
    start = time.time()

    for number, item in enumerate(answers, 1):
        reply = ask(essay["question"], essay["points"], item["answer"])
        predicted = {p["id"] for p in reply["points"] if p["covered"]}
        expected = set(item["covered"])

        point_hits += sum(
            (i in predicted) == (i in expected) for i in range(len(essay["points"]))
        )
        if predicted == expected:
            exact += 1
        else:
            print(f"#{number} غلط | المتوقع {sorted(expected)} | الموديل {sorted(predicted)}")
            print("   ", item["answer"][:80])

    print()
    print(f"مطابقة كاملة: {exact}/{len(answers)}")
    print(f"النقط الفردية: {point_hits}/{total_points} ({100 * point_hits / total_points:.0f}%)")
    print(f"الوقت: {time.time() - start:.0f} ثانية")


if __name__ == "__main__":
    main()