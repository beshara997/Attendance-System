import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from server import auth

router = APIRouter(prefix="/admin")

USERNAME = re.compile(r"^[a-z0-9_.-]{3,32}$")
ROLE_NAME = re.compile(r"^[a-z][a-z0-9_]{1,19}$")


def public(username, user):
    return {"username": username, "name": user.get("name", ""), "role": user["role"],
            "student_id": user.get("student_id")}


def admins_count(users):
    return sum(1 for u in users.values() if u["role"] == auth.ADMIN_ROLE)


def check_password(password):
    if len(password) < 8:
        raise HTTPException(400, "كلمة السر لازم تبقى 8 حروف على الأقل")


def check_grantable(actor, roles, role):
    """الدور لازم يكون موجود، ومتخطاش صلاحيات اللي بينفذ."""
    if role not in roles:
        raise HTTPException(400, "الدور ده مش موجود")
    if not auth.within(actor["permissions"], roles[role]):
        raise HTTPException(403, "مينفعش تدّي دور صلاحياته أكبر من صلاحياتك")


# ===== نظرة عامة (المستخدمين + الأدوار) =====
@router.get("/overview")
def overview(actor=Depends(auth.require_any("users:manage", "roles:manage"))):
    users = auth.load_users()
    can_users = auth.has(actor["permissions"], "users:manage")
    return {
        "users": [public(n, u) for n, u in sorted(users.items())] if can_users else [],
        "roles": auth.load_roles(),
        "permissions": auth.PERMISSIONS,
        "builtin": list(auth.BUILTIN_ROLES),
        "me": actor["username"],
    }


# ===== المستخدمين =====
class NewUser(BaseModel):
    username: str
    name: str = ""
    password: str
    role: str
    student_id: str | None = None


class UserPatch(BaseModel):
    name: str | None = None
    password: str | None = None
    role: str | None = None
    student_id: str | None = None


@router.post("/users")
def create_user(data: NewUser, actor=Depends(auth.require("users:manage"))):
    username = data.username.strip().lower()
    if not USERNAME.match(username):
        raise HTTPException(400, "اسم المستخدم 3 إلى 32 حرف إنجليزي أو أرقام أو _ . -")
    check_password(data.password)

    users, roles = auth.load_users(), auth.load_roles()
    if username in users:
        raise HTTPException(409, "اسم المستخدم موجود قبل كده")
    check_grantable(actor, roles, data.role)

    users[username] = {"name": data.name.strip()[:80], "password": auth.hash_password(data.password),
                       "role": data.role, "student_id": (data.student_id or "").strip() or None}
    auth.save_users(users)
    return public(username, users[username])


@router.patch("/users/{username}")
def update_user(username: str, data: UserPatch, actor=Depends(auth.require("users:manage"))):
    users, roles = auth.load_users(), auth.load_roles()
    user = users.get(username)
    if not user:
        raise HTTPException(404, "المستخدم مش موجود")
    if not auth.within(actor["permissions"], roles.get(user["role"], [])):
        raise HTTPException(403, "مينفعش تعدّل مستخدم صلاحياته أكبر من صلاحياتك")

    if data.role is not None and data.role != user["role"]:
        check_grantable(actor, roles, data.role)
        if user["role"] == auth.ADMIN_ROLE and admins_count(users) == 1:
            raise HTTPException(400, "ده آخر أدمن، مينفعش تغير دوره")
        user["role"] = data.role
    if data.name is not None:
        user["name"] = data.name.strip()[:80]
    if data.student_id is not None:
        user["student_id"] = data.student_id.strip() or None
    if data.password:
        check_password(data.password)
        user["password"] = auth.hash_password(data.password)

    auth.save_users(users)
    return public(username, user)


@router.delete("/users/{username}")
def delete_user(username: str, actor=Depends(auth.require("users:manage"))):
    users, roles = auth.load_users(), auth.load_roles()
    user = users.get(username)
    if not user:
        raise HTTPException(404, "المستخدم مش موجود")
    if username == actor["username"]:
        raise HTTPException(400, "مينفعش تمسح حسابك")
    if not auth.within(actor["permissions"], roles.get(user["role"], [])):
        raise HTTPException(403, "مينفعش تمسح مستخدم صلاحياته أكبر من صلاحياتك")
    if user["role"] == auth.ADMIN_ROLE and admins_count(users) == 1:
        raise HTTPException(400, "ده آخر أدمن")

    del users[username]
    auth.save_users(users)
    return {"ok": True}


# ===== الأدوار =====
class RoleBody(BaseModel):
    permissions: list[str]


@router.put("/roles/{name}")
def put_role(name: str, data: RoleBody, actor=Depends(auth.require("roles:manage"))):
    """بيعمل الدور لو مش موجود، ولو موجود بيبدّل صلاحياته (زيادة أو نقصان)."""
    if name == auth.ADMIN_ROLE:
        raise HTTPException(403, "دور الأدمن ثابت")
    if not ROLE_NAME.match(name):
        raise HTTPException(400, "اسم الدور: حروف إنجليزي صغيرة وأرقام و _ (2 إلى 20)")

    unknown = [p for p in data.permissions if p not in auth.PERMISSIONS]
    if unknown:
        raise HTTPException(400, f"صلاحيات مش معروفة: {', '.join(unknown)}")
    permissions = sorted(set(data.permissions))

    roles = auth.load_roles()
    if not auth.within(actor["permissions"], roles.get(name, [])):
        raise HTTPException(403, "مينفعش تعدّل دور صلاحياته أكبر من صلاحياتك")
    if not auth.within(actor["permissions"], permissions):
        raise HTTPException(403, "مينفعش تدّي صلاحية مش عندك")

    roles[name] = permissions
    auth.save_roles(roles)
    return {"name": name, "permissions": permissions}


@router.delete("/roles/{name}")
def delete_role(name: str, actor=Depends(auth.require("roles:manage"))):
    roles = auth.load_roles()
    if name in auth.BUILTIN_ROLES:
        raise HTTPException(403, "الأدوار الأساسية مينفعش تتمسح")
    if name not in roles:
        raise HTTPException(404, "الدور مش موجود")
    if not auth.within(actor["permissions"], roles[name]):
        raise HTTPException(403, "مينفعش تمسح دور صلاحياته أكبر من صلاحياتك")
    if any(u["role"] == name for u in auth.load_users().values()):
        raise HTTPException(400, "فيه مستخدمين على الدور ده، غيّر دورهم الأول")

    del roles[name]
    auth.save_roles(roles)
    return {"ok": True}
