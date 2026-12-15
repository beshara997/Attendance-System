"""المصادقة والصلاحيات.

المكان الوحيد اللي بيعرف شكل users.json وroles.json وبيدير الجلسات.
أي router بيطلب صلاحية بالشكل ده:  Depends(require("اسم:الصلاحية"))
"""
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from pathlib import Path

from fastapi import Depends, HTTPException, Request

from config import PROJECT_DIR

# الملفات دي جوه "attendance files" اللي في .gitignore، فالباسوردات مش بتترفع على GitHub
ACCESS_DIR = Path(PROJECT_DIR) / "attendance files" / "access"
USERS_FILE = ACCESS_DIR / "users.json"
ROLES_FILE = ACCESS_DIR / "roles.json"

COOKIE_NAME = "session"
SESSION_SECONDS = 8 * 3600
MAX_FAILS = 5          # محاولات غلط قبل القفل
LOCK_SECONDS = 300     # مدة القفل
PBKDF2_ROUNDS = 600_000

ADMIN_ROLE = "admin"
BUILTIN_ROLES = ("admin", "leader", "user")

# كل صلاحية = مفتاح + وصف. "*" معناها كل حاجة (للأدمن بس) وهي مش في القايمة دي.
PERMISSIONS = {
    "attendance:read": "عرض الحضور",
    "alerts:read": "عرض التنبيهات وصور الأشخاص الغرباء",
    "alerts:identify": "تعريف الشخص الغريب وإضافة رقم تليفونه",
    "quiz:take": "حل اختبار الفهم",
    "quiz:manage": "إدارة الاختبارات وحل الاختبار بأي رقم طالب",
    "self:read": "قراءة بياناته الشخصية",
    "users:manage": "إدارة المستخدمين",
    "roles:manage": "تعديل صلاحيات الأدوار",
}

DEFAULT_ROLES = {
    "admin": ["*"],
    "leader": ["alerts:read", "alerts:identify", "self:read"],
    "user": ["self:read"],
}

_file_lock = threading.RLock()
_lock = threading.Lock()
_sessions = {}   # token -> {"username", "expires"}
_fails = {}      # "ip|username" -> (عدد المحاولات الغلط, وقت انتهاء القفل)


# ===== ملفات JSON =====
def _read_json(path, default):
    if not path.exists():
        return default
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def _write_json(path, data):
    # بنكتب في ملف مؤقت الأول عشان الأصلي ميبوظش لو البرنامج وقع
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    try:
        os.chmod(temp, 0o600)
    except OSError:
        pass
    os.replace(temp, path)


def load_roles():
    with _file_lock:
        roles = _read_json(ROLES_FILE, None)
        if roles is None:
            roles = {name: list(perms) for name, perms in DEFAULT_ROLES.items()}
            _write_json(ROLES_FILE, roles)
    roles[ADMIN_ROLE] = ["*"]  # الأدمن ثابت، حتى لو الملف اتعدل بإيد
    return roles


def save_roles(roles):
    with _file_lock:
        _write_json(ROLES_FILE, roles)


def load_users():
    with _file_lock:
        return _read_json(USERS_FILE, {})


def save_users(users):
    with _file_lock:
        _write_json(USERS_FILE, users)


# ===== الباسورد =====
def hash_password(password):
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), PBKDF2_ROUNDS)
    return f"pbkdf2_sha256${PBKDF2_ROUNDS}${salt}${digest.hex()}"


def verify_password(password, stored):
    try:
        _, rounds, salt, expected = stored.split("$")
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(rounds))
    except ValueError:
        return False
    return hmac.compare_digest(digest.hex(), expected)


# بنتحقق من باسورد وهمي لما اسم المستخدم مش موجود، عشان الوقت يبقى زي بعضه
_DUMMY_HASH = hash_password("dummy-password")


# ===== الصلاحيات =====
def has(permissions, needed):
    return "*" in permissions or needed in permissions


def within(actor_permissions, target_permissions):
    """هل اللي بينفذ يقدر يدّي أو يعدّل الصلاحيات دي؟ (مينفعش يدّي حاجة مش عنده)"""
    if "*" in actor_permissions:
        return True
    return "*" not in target_permissions and set(target_permissions) <= set(actor_permissions)


# ===== الجلسات =====
def login(username, password, ip):
    """بترجع (token, username) أو بترمي 401 / 429."""
    username = username.strip().lower()
    key = f"{ip}|{username}"
    now = time.time()

    with _lock:
        _, locked_until = _fails.get(key, (0, 0))
        if locked_until > now:
            raise HTTPException(429, "محاولات كتير غلط، جرّب بعد شوية")

    user = load_users().get(username)
    ok = verify_password(password, user["password"] if user else _DUMMY_HASH)

    with _lock:
        if not (ok and user):
            count = _fails.get(key, (0, 0))[0] + 1
            _fails[key] = (0, now + LOCK_SECONDS) if count >= MAX_FAILS else (count, 0)
            raise HTTPException(401, "اسم المستخدم أو كلمة السر غلط")

        _fails.pop(key, None)
        for token, session in list(_sessions.items()):
            if session["expires"] < now:
                del _sessions[token]
        token = secrets.token_urlsafe(32)
        _sessions[token] = {"username": username, "expires": now + SESSION_SECONDS}
    return token, username


def logout(token):
    with _lock:
        _sessions.pop(token, None)


def current_user(request: Request):
    token = request.cookies.get(COOKIE_NAME)
    with _lock:
        session = _sessions.get(token)
    if not session or session["expires"] < time.time():
        raise HTTPException(401, "سجّل دخول الأول")

    # بنقرا الملفات في كل طلب، فأي تعديل في الأدوار أو حذف مستخدم بيسري فوراً
    user = load_users().get(session["username"])
    if not user:
        raise HTTPException(401, "الحساب ده اتمسح")

    return {
        "username": session["username"],
        "name": user.get("name") or session["username"],
        "role": user["role"],
        "student_id": user.get("student_id"),
        "permissions": load_roles().get(user["role"], []),
    }


def require(permission):
    def check(user=Depends(current_user)):
        if not has(user["permissions"], permission):
            raise HTTPException(403, "مفيش عندك صلاحية للعملية دي")
        return user
    return check


def require_any(*permissions):
    def check(user=Depends(current_user)):
        if not any(has(user["permissions"], p) for p in permissions):
            raise HTTPException(403, "مفيش عندك صلاحية للعملية دي")
        return user
    return check
