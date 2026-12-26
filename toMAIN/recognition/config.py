from pathlib import Path


# Paths for the project

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_DIR = PROJECT_ROOT / 'toMAIN/database/database.py'

MODEL_ROOT = PROJECT_ROOT

UNKNOWN_DIR = PROJECT_ROOT / 'attendance files' / 'unknown'

# for camera
CAMERA_MODE = "auto"          # "auto" | "usb" | "wifi"
WIFI_IP = "192.168.1.128"     # العنوان اللي IP Webcam بيعرضه
CAMERA_PORT = 8080
CAMERA_RESOLUTION = "1280x720"
CAMERA_QUALITY = 50           # 0 - 100
STREAM_URL = 'http://192.168.1.128:8080/video'

# for model

MODEL_NAME = 'buffalo_l'

ALLOWED_MODULED = ['detection', 'recognition']

PROVIDERS = ['CUDAExecutionProvider', 'CPUExecutionProvider']

# face Detection

DET_SIZE = (640, 640)

# face matching

THRESHOLD = 0.4

# unknown people

UNKNOWN_MIN_FRAMES = 5

UNKNOWN_MATCH = 0.5

UNKNOWN_MAX_IMAGES = 5

UNKNOWN_SAVE_EVERY = 1.0

UNKNOWN_CANDIDATE_TTL = 30

# for enrollment

ALLOWED_MODULED = ['detection', 'recognition', 'landmark_3d_68']

DATASET_DIR = PROJECT_ROOT / 'dataset'