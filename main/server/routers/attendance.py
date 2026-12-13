from fastapi import APIRouter

from server import data

router = APIRouter()


@router.get("/attendance")
def get_attendance():
    return data.read_attendance()
