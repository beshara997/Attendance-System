from fastapi import APIRouter

from server import data

router = APIRouter()


@router.get("/alerts")
def get_alerts():
    return data.read_alerts()
