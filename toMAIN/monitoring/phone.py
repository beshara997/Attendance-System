import math

from ultralytics import YOLO

from .config import (ACTION_SECONDS, MAX_GAP_SECONDS, PHONE_CLASS, PHONE_CONF,
                     PHONE_DISTANCE, PHONE_IMG_SIZE, PHONE_MODEL_NAME)
from .tracker import DEVICE


class Phone:
    """Count +1 for every full period of holding a phone."""

    def __init__(self):
        self.model = YOLO(PHONE_MODEL_NAME)
        self.timers = {}  # code -> [start, last seen, counted]
        self.counts = {}
        self.boxes = []

    def update(self, frame, result, codes, now):
        found = self.model.predict(frame, classes=[PHONE_CLASS], conf=PHONE_CONF,
                                   imgsz=PHONE_IMG_SIZE, device=DEVICE,
                                   verbose=False)[0]
        self.boxes = found.boxes.xyxy.int().tolist()
        if result.boxes.id is None:
            return

        ids = result.boxes.id.int().tolist()
        people = result.boxes.xyxy.tolist()
        keypoints = result.keypoints.data.tolist()
        holders = set()

        for x1, y1, x2, y2 in self.boxes:
            center = ((x1 + x2) / 2, (y1 + y2) / 2)
            near = []
            for track_id, box, points in zip(ids, people, keypoints):
                limit = PHONE_DISTANCE * (box[2] - box[0])
                for x, y, conf in (points[9], points[10]):  # wrists
                    distance = math.dist(center, (x, y))
                    if conf > 0.5 and distance < limit:
                        near.append((distance, track_id))
            if near:
                holder = min(near)[1]
                if holder in codes:
                    holders.add(codes[holder])

        for code in holders:
            self._count(code, now)

    def _count(self, code, now):
        timer = self.timers.get(code)
        if timer is None or now - timer[1] > MAX_GAP_SECONDS:
            timer = self.timers[code] = [now, now, 0]
        timer[1] = now
        full = int((now - timer[0]) // ACTION_SECONDS)
        if full > timer[2]:
            self.counts[code] = self.counts.get(code, 0) + full - timer[2]
            timer[2] = full
            print("phone:", code, self.counts[code])