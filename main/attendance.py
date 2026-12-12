import csv
import logging
import os
from datetime import datetime


class Attendance:
    """ملف واحد ثابت: صف لكل طالب، وعمود لكل يوم."""

    def __init__(self, students, folder, min_frames=3):
        self.min_frames = min_frames
        self.streak = {}  # الطالب -> عدد الفريمات المتتالية
        self.today = datetime.now().strftime("%Y-%m-%d")

        os.makedirs(folder, exist_ok=True)
        self.path = os.path.join(folder, "attendance.csv")

        self.days, self.rows = self._load()

        for student in students:
            student_id, _, name = student.partition("_")
            self.rows.setdefault(student_id, {"id": student_id, "name": name})

        if self.today not in self.days:
            self.days.append(self.today)

        # لو اتسجل حضور النهارده قبل كده منمسحوش
        for row in self.rows.values():
            if not row.get(self.today):
                row[self.today] = "ما حضرش"

        self._save()

    def update(self, seen):
        """seen: قاموس {الطالب: الدرجة} للمعروفين في الفريم الحالي."""
        self.streak = {name: self.streak.get(name, 0) + 1 for name in seen}

        for student, count in self.streak.items():
            row = self.rows[student.partition("_")[0]]
            if count >= self.min_frames and row[self.today] == "ما حضرش":
                row[self.today] = f"حضر {datetime.now():%H:%M}"
                self._save()
                logging.info("اتسجل حضور: %s (%.2f)", student, seen[student])

    def _load(self):
        if not os.path.exists(self.path):
            return [], {}

        with open(self.path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            days = [c for c in (reader.fieldnames or []) if c not in ("id", "name")]
            rows = {row["id"]: row for row in reader}
        return days, rows

    def _save(self):
        # بنكتب في ملف مؤقت الأول عشان الأصلي ميبوظش لو البرنامج وقع
        temp_path = self.path + ".tmp"
        with open(temp_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=["id", "name"] + self.days, restval="")
            writer.writeheader()
            writer.writerows(self.rows.values())
        os.replace(temp_path, self.path)