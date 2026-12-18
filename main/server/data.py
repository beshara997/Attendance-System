"""المكان الوحيد اللي بيعرف شكل ملفات البيانات. أي router بيقرا من هنا بس."""
import csv
import json
import os
from datetime import datetime

from config import ATTENDANCE_DIR, EVENTS_FILE, UNKNOWN_DIR
from database import db   # مع باقي الـimports فوق

IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png")


def _read_csv(path):
    if not os.path.exists(path):
        return [], []
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        return list(reader.fieldnames or []), list(reader)


def _parse_cell(value):
    """'حضر 14:25' -> ('present', '14:25')  |  'ما حضرش' -> ('absent', '')"""
    value = (value or "").strip()
    if value.startswith("حضر"):
        return "present", value.partition(" ")[2]
    if value:
        return "absent", ""
    return "none", ""


def read_attendance():
    today = datetime.now().strftime("%Y-%m-%d")
    with db.session() as conn:
        students = conn.execute(
            "SELECT student_id, name FROM students ORDER BY student_id").fetchall()
        previous = conn.execute(
            "SELECT DISTINCT day FROM attendance WHERE day < ? ORDER BY day DESC LIMIT 6",
            (today,)).fetchall()
        days = sorted(r["day"] for r in previous) + [today]
        marks = {
            (r["student_id"], r["day"]): r["time"]
            for r in conn.execute(
                f"SELECT student_id, day, time FROM attendance WHERE day IN ({','.join('?' * len(days))})",
                days)
        }

    rows = []
    for s in students:
        time_ = marks.get((s["student_id"], today))
        rows.append({
            "id": s["student_id"], "name": s["name"],
            "status": "present" if time_ else "absent",
            "time": time_ or "",
            "history": {d: "present" if (s["student_id"], d) in marks else "absent" for d in days},
        })

    present = sum(1 for r in rows if r["status"] == "present")
    return {"today": today, "days": days, "students": rows,
            "present": present, "total": len(rows)}

def unknown_images(label):
    folder = os.path.join(UNKNOWN_DIR, label)
    if not os.path.isdir(folder):
        return []
    names = sorted(n for n in os.listdir(folder) if n.lower().endswith(IMAGE_EXTENSIONS))
    return [f"/api/media/unknown/{label}/{n}" for n in names]


def unknown_info(label):
    """الاسم والتليفون اللي الليدر كتبهم للشخص الغريب (لو اتعرّف)."""
    path = os.path.join(UNKNOWN_DIR, label, "info.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def read_alerts():
    _, rows = _read_csv(EVENTS_FILE)
    alerts = [{"id": r["who"], "time": r["time"], "images": unknown_images(r["who"]),
               "info": unknown_info(r["who"])}
              for r in rows if r.get("type") == "unknown_person"]
    return list(reversed(alerts))  # الأحدث الأول
