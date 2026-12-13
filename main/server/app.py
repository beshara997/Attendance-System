import os
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from config import UNKNOWN_DIR
from server.routers import alerts, attendance

from server.routers import alerts, attendance, quiz   # سطر 9
ROUTERS = [attendance, alerts, quiz]                    # سطر 12

# كل ميزة = router جديد. ضيفه هنا، ومفيش حاجة تانية تتغير.
ROUTERS = [attendance, alerts]

WEB_DIR = Path(__file__).resolve().parent.parent / "web"

app = FastAPI(title="Attendance System")

for module in ROUTERS:
    app.include_router(module.router, prefix="/api")


@app.get("/api/health")
def health():
    return {"ok": True, "time": datetime.now().strftime("%H:%M:%S")}


os.makedirs(UNKNOWN_DIR, exist_ok=True)
app.mount("/media/unknown", StaticFiles(directory=UNKNOWN_DIR), name="unknown")
app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
