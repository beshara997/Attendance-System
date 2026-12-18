import logging
import os

# ===== PATHS =====
PROJECT_DIR = r"/home/beshara/projects/Attendance System"
DATASET = os.path.join(PROJECT_DIR, "dataset")
ATTENDANCE_DIR = os.path.join(PROJECT_DIR, "attendance files", "known")
LOG_DIR = os.path.join(PROJECT_DIR, "logs")
UNKNOWN_DIR = os.path.join(PROJECT_DIR, "attendance files", "unknown")
EVENTS_FILE = os.path.join(PROJECT_DIR, "attendance files", "events.csv")
DB_FILE = os.path.join(PROJECT_DIR, "attendance files", "project.db")
# ===== CAMERA =====
STREAM_URL = "http://192.168.1.128:8080/video"

# ===== RECOGNITION =====
THRESHOLD = 0.4        # أقل من كده = unknown
DET_SIZE = (320, 320)  # كبرها لـ (640, 640) لو الوشوش البعيدة مش بتتلقط

# ===== UNKNOWN PEOPLE =====
UNKNOWN_MIN_FRAMES = 5        # كام مرة يتشاف قبل ما نعتبره شخص غريب فعلاً
UNKNOWN_MATCH = 0.5           # لو صورتين غريبين درجة شبههم فوق ده = نفس الشخص
UNKNOWN_MAX_IMAGES = 5        # أقصى عدد صور بنحفظها لكل شخص غريب
UNKNOWN_SAVE_EVERY = 1.0      # ثواني بين كل صورة والتانية
UNKNOWN_CANDIDATE_TTL = 30    # ثواني نستنى قبل ما ننسى مرشح لسه متأكدناش منه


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