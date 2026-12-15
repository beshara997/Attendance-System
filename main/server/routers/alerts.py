import json
import logging
import re
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from config import UNKNOWN_DIR
from events import log_event
from server import auth, data

router = APIRouter()

LABEL = re.compile(r"^unknown_\d{3,}$")
IMAGE = re.compile(r"^[\w.-]+\.(jpg|jpeg|png)$", re.IGNORECASE)
PHONE = re.compile(r"^\+?\d{8,15}$")


@router.get("/alerts")
def get_alerts(user=Depends(auth.require("alerts:read"))):
    return data.read_alerts()


@router.get("/media/unknown/{label}/{name}")
def unknown_image(label: str, name: str, user=Depends(auth.require("alerts:read"))):
    """صور الغرباء بتتقدم من هنا بس، ولازم تسجيل دخول وصلاحية."""
    path = Path(UNKNOWN_DIR) / label / name
    if not (LABEL.match(label) and IMAGE.match(name) and path.is_file()):
        raise HTTPException(404, "الصورة مش موجودة")
    return FileResponse(path, headers={"Cache-Control": "private, max-age=300"})


class Identity(BaseModel):
    name: str
    phone: str


@router.post("/alerts/{label}/identify")
def identify(label: str, identity: Identity, user=Depends(auth.require("alerts:identify"))):
    folder = Path(UNKNOWN_DIR) / label
    if not (LABEL.match(label) and folder.is_dir()):
        raise HTTPException(404, "الشخص ده مش موجود")

    name = identity.name.strip()
    phone = re.sub(r"[\s-]", "", identity.phone)
    if not name or len(name) > 80:
        raise HTTPException(400, "اكتب الاسم (لحد 80 حرف)")
    if not PHONE.match(phone):
        raise HTTPException(400, "رقم التليفون غلط (أرقام بس، من 8 لـ 15 رقم)")

    info = {"name": name, "phone": phone, "by": user["username"],
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    (folder / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")

    log_event("unknown_identified", label, user["username"])  # من غير رقم التليفون
    logging.info("%s عرّف %s", user["username"], label)
    return info
