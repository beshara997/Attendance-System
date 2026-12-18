import logging
from datetime import datetime

from database import db


class Attendance:
    """الحضور بيتسجل في قاعدة البيانات: صف لكل (طالب، يوم)."""

    def __init__(self, students, min_frames=3):
        self.min_frames = min_frames
        self.streak = {}  # الطالب -> عدد الفريمات المتتالية
        self.marked = set()
        self.marked_day = None

        db.init()
        with db.session() as conn:
            for student in students:
                student_id, _, name = student.partition("_")
                db.ensure_student(conn, student_id, name)

    def update(self, seen):
        """seen: قاموس {الطالب: الدرجة} للمعروفين في الفريم الحالي."""
        self.streak = {name: self.streak.get(name, 0) + 1 for name in seen}

        now = datetime.now()
        day = now.strftime("%Y-%m-%d")
        if day != self.marked_day:  # يوم جديد (أو أول مرة)
            self.marked = db.present_ids(day)
            self.marked_day = day

        for student, count in self.streak.items():
            student_id = student.partition("_")[0]
            if count >= self.min_frames and student_id not in self.marked:
                db.mark_present(student_id, day, now.strftime("%H:%M"))
                self.marked.add(student_id)
                logging.info("اتسجل حضور: %s (%.2f)", student, seen[student])