"""المكان الوحيد اللي بيعرف شكل ملفات البيانات. أي router بيقرا من هنا بس."""
import csv
import json
import os
from datetime import datetime

from config import ATTENDANCE_DIR, EVENTS_FILE, UNKNOWN_DIR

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
    fields, rows = _read_csv(os.path.join(ATTENDANCE_DIR, "attendance.csv"))
    days = [c for c in fields if c not in ("id", "name")]
    today = datetime.now().strftime("%Y-%m-%d")

    students = []
    for row in rows:
        status, time_ = _parse_cell(row.get(today))
        history = {day: _parse_cell(row.get(day))[0] for day in days[-7:]}
        students.append({"id": row["id"], "name": row["name"],
                         "status": status, "time": time_, "history": history})

    present = sum(1 for s in students if s["status"] == "present")
    return {"today": today, "days": days[-7:], "students": students,
            "present": present, "total": len(students)}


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
