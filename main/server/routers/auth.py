from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel

from server import auth, data

router = APIRouter()


class Credentials(BaseModel):
    username: str
    password: str


@router.post("/auth/login")
def login(credentials: Credentials, request: Request, response: Response):
    ip = request.client.host if request.client else "unknown"
    token, _ = auth.login(credentials.username, credentials.password, ip)
    # httponly: الجافاسكربت مش بيقرا الكوكي. samesite=lax: المواقع التانية مش بتبعته مع POST.
    response.set_cookie(auth.COOKIE_NAME, token, max_age=auth.SESSION_SECONDS,
                        httponly=True, samesite="lax")
    return {"ok": True}


@router.post("/auth/logout")
def logout(request: Request, response: Response):
    auth.logout(request.cookies.get(auth.COOKIE_NAME))
    response.delete_cookie(auth.COOKIE_NAME)
    return {"ok": True}


@router.get("/me")
def me(user=Depends(auth.current_user)):
    return user


@router.get("/me/attendance")
def my_attendance(user=Depends(auth.require("self:read"))):
    """بيانات المستخدم نفسه بس: الصف بتاعه في جدول الحضور."""
    table = data.read_attendance()
    mine = None
    if user["student_id"]:
        mine = next((s for s in table["students"] if s["id"] == user["student_id"]), None)
    return {"today": table["today"], "days": table["days"], "student": mine}
