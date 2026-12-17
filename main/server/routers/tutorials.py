import json
import os
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from server import auth

FILE = Path(__file__).resolve().parents[2] / "quiz" / "tutorials.json"

router = APIRouter(prefix="/tutorials")


class Tutorial(BaseModel):
    title: str
    content: str
    section: Optional[int] = None   # رقم قسم الأسئلة المرتبط بيه (اختياري)
    published: bool = False


def load():
    return json.loads(FILE.read_text(encoding="utf-8")) if FILE.exists() else []


def save(items):
    temp = FILE.with_suffix(".tmp")
    temp.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp, FILE)


def check(data):
    if not data.title.strip() or not data.content.strip():
        raise HTTPException(400, "العنوان والنص مطلوبين")


@router.get("")
def published(user=Depends(auth.require("quiz:take"))):
    return [t for t in load() if t["published"]]


@router.get("/manage")
def manage_list(user=Depends(auth.require("quiz:manage"))):
    return load()


@router.post("/manage")
def manage_add(data: Tutorial, user=Depends(auth.require("quiz:manage"))):
    check(data)
    items = load()
    numbers = [int(t["id"][1:]) for t in items if t["id"][1:].isdigit()]
    item = {"id": f"t{max(numbers, default=0) + 1}", **data.model_dump()}
    items.append(item)
    save(items)
    return {"tutorial": item}


@router.put("/manage/{tutorial_id}")
def manage_edit(tutorial_id: str, data: Tutorial, user=Depends(auth.require("quiz:manage"))):
    check(data)
    items = load()
    index = next((i for i, t in enumerate(items) if t["id"] == tutorial_id), None)
    if index is None:
        raise HTTPException(404, "التوتوريال مش موجود")
    items[index] = {"id": tutorial_id, **data.model_dump()}
    save(items)
    return {"tutorial": items[index]}


@router.delete("/manage/{tutorial_id}")
def manage_delete(tutorial_id: str, user=Depends(auth.require("quiz:manage"))):
    items = load()
    left = [t for t in items if t["id"] != tutorial_id]
    if len(left) == len(items):
        raise HTTPException(404, "التوتوريال مش موجود")
    save(left)
    return {"deleted": tutorial_id}