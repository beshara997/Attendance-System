import logging
import os

# ===== PATHS =====
PROJECT_DIR = r"/home/beshara/projects/Attendance System"
DATASET = os.path.join(PROJECT_DIR, "dataset")
ATTENDANCE_DIR = os.path.join(PROJECT_DIR, "attendance files", "known")
LOG_DIR = os.path.join(PROJECT_DIR, "logs")

# ===== CAMERA =====
STREAM_URL = "http://192.168.1.128:8080/video"

# ===== RECOGNITION =====
THRESHOLD = 0.4        # أقل من كده = unknown
DET_SIZE = (320, 320)  # كبرها لـ (640, 640) لو الوشوش البعيدة مش بتتلقط


def setup_logging():
    """بتتشغل مرة واحدة من main.py بس."""
    os.makedirs(LOG_DIR, exist_ok=True)
    logging.basicConfig(
        filename=os.path.join(LOG_DIR, "app.log"),
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        encoding="utf-8",
        force=True,
    )