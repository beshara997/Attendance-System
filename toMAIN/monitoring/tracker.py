import torch
from ultralytics import YOLO

from .config import IMG_SIZE, MODEL_NAME, TRACKER

DEVICE = 0 if torch.cuda.is_available() else "cpu"


def load_model():
    return YOLO(MODEL_NAME)


def track_people(model, frame):
    """Detect people and keep the same id for each one across frames."""
    return model.track(frame, persist=True, tracker=TRACKER,
                       imgsz=IMG_SIZE, device=DEVICE, verbose=False)[0]