"""بيعمل أول حساب أدمن (أو بيغير باسورده). بيتشغل مرة من الـ terminal:

    python main/create_admin.py

الباسورد بيتكتب مخفي ومش بيتحفظ غير مشفر في attendance files/access/users.json
"""
import getpass
import re
import sys

from server import auth

USERNAME = re.compile(r"^[a-z0-9_.-]{3,32}$")


def main():
    auth.load_roles()  # يتأكد إن roles.json موجود
    username = input("اسم المستخدم (إنجليزي): ").strip().lower()
    if not USERNAME.match(username):
        sys.exit("اسم المستخدم 3 إلى 32 حرف إنجليزي أو أرقام أو _ . -")

    users = auth.load_users()
    if username in users:
        if input("المستخدم موجود. تغير الباسورد بس؟ (y/n): ").strip().lower() != "y":
            return
        name = users[username].get("name", "")
        student_id = users[username].get("student_id")
    else:
        name = input("الاسم اللي هيظهر: ").strip()
        student_id = None

    password = getpass.getpass("كلمة السر (8 حروف على الأقل): ")
    if len(password) < 8:
        sys.exit("كلمة السر قصيرة")
    if password != getpass.getpass("اكتبها تاني: "):
        sys.exit("الكلمتين مش زي بعض")

    role = users.get(username, {}).get("role", auth.ADMIN_ROLE)
    users[username] = {"name": name, "password": auth.hash_password(password),
                       "role": role, "student_id": student_id}
    auth.save_users(users)
    print(f"تمام. الحساب {username} (الدور: {role}) جاهز.")


if __name__ == "__main__":
    main()
