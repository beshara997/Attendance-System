from fastapi import APIRouter, Depends

from server import auth, data

router = APIRouter()


@router.get("/attendance")
def get_attendance(user=Depends(auth.require("attendance:read"))):
    return data.read_attendance()
