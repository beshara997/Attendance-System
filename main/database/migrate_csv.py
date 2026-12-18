import csv
import os

from config import ATTENDANCE_DIR
from database import db


def main():
    db.init()
    path = os.path.join(ATTENDANCE_DIR, "attendance.csv")
    students = records = 0

    with db.session() as conn:
        # 1) الحضور القديم من الـCSV
        if os.path.exists(path):
            with open(path, newline="", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                days = [c for c in (reader.fieldnames or []) if c not in ("id", "name")]
                for row in reader:
                    db.ensure_student(conn, row["id"], row["name"])
                    students += 1
                    for day in days:
                        value = (row.get(day) or "").strip()
                        if value.startswith("حضر"):
                            time_ = value.partition(" ")[2] or "00:00"
                            cur = conn.execute(
                                "INSERT OR IGNORE INTO attendance (student_id, day, time, source) "
                                "VALUES (?, ?, ?, 'camera')",
                                (row["id"], day, time_),
                            )
                            records += cur.rowcount

        # 2) أي حساب مربوط برقم طالب ومش موجود في students
        from server import auth
        for user in auth.load_users().values():
            if user.get("student_id"):
                db.ensure_student(conn, user["student_id"], user.get("name") or "", overwrite=False)

    print(f"طلاب من الـCSV: {students} | سجلات حضور اتنقلت: {records}")


if __name__ == "__main__":
    main()