import time
from pathlib import Path
import cv2 

from ..config import (
    UNKNOWN_DIR,
    UNKNOWN_MIN_FRAMES,
    UNKNOWN_MAX_IMAGES,
    UNKNOWN_SAVE_EVERY,
)

class UnknownManager :
    def __init__(self) :
        self.unknown_dir = Path(UNKNOWN_DIR)
        self.unknown_dir.mkdir(parents=True, exist_ok=True)

        self.candidates = {}

        def process(self, frame, embedding) :
            # in anthor time 
            pass