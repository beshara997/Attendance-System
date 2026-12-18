import os
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from config import UNKNOWN_DIR
from server import auth as access
from server.routers import admin, alerts, attendance, auth, exams, quiz, tutorials

# كل ميزة = router جديد. ضيفه هنا، ومفيش حاجة تانية تتغير.
ROUTERS = [auth, admin, attendance, alerts, quiz, tutorials, exams]
WEB_DIR = Path(__file__).resolve().parent.parent / "web"

access.load_roles()  # بيعمل roles.json بالأدوار الافتراضية لو مش موجود

app = FastAPI(title="Attendance System")

for module in ROUTERS:
    app.include_router(module.router, prefix="/api")


@app.get("/api/health")
def health():
    return {"ok": True, "time": datetime.now().strftime("%H:%M:%S")}


# صور الغرباء بتتقدم من router التنبيهات (بتحتاج صلاحية)، مش من mount عام
os.makedirs(UNKNOWN_DIR, exist_ok=True)
app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
