"""Keep the best picture of every unknown person."""

import logging
import time

import cv2
import numpy as np

from toMAIN.database.database import add_unknown, load_unknown_today

from ..config import THRESHOLD

MARGIN = 0.05          # ignore faces that are close to a student's score
SAME_PERSON = 0.4      # similarity between two faces of one person
COLLECT_SECONDS = 2.0  # watch the person this long before saving
MIN_FRAMES = 10
LOST_AFTER = 1.0       # forget a face that disappeared
MIN_WIDTH = 40


def crop_face(frame, bbox, pad=0.3):
    x1, y1, x2, y2 = bbox
    dx, dy = int((x2 - x1) * pad), int((y2 - y1) * pad)
    return frame[max(y1 - dy, 0):y2 + dy, max(x1 - dx, 0):x2 + dx].copy()


def face_quality(frame, face):
    x1, y1, x2, y2 = face.bbox.astype(int)
    crop = frame[max(y1, 0):y2, max(x1, 0):x2]
    if x2 - x1 < MIN_WIDTH or crop.size == 0:
        return 0.0

    gray = cv2.cvtColor(cv2.resize(crop, (112, 112)), cv2.COLOR_BGR2GRAY)
    sharpness = min(cv2.Laplacian(gray, cv2.CV_64F).var() / 300, 1.0)
    size = min((x2 - x1) / 112, 1.0)

    # kps: left eye, right eye, nose, mouth corners
    left_eye, right_eye, nose = face.kps[:3]
    eye_distance = max(np.linalg.norm(right_eye - left_eye), 1.0)
    offset = abs(nose[0] - (left_eye[0] + right_eye[0]) / 2) / eye_distance
    frontal = max(1.0 - offset, 0.0)

    return float(face.det_score * sharpness * size * frontal)


class UnknownManager:
    def __init__(self, db):
        self.db = db
        self.saved = load_unknown_today(db)
        self.pending = []

    def _is_saved(self, embedding):
        return any(np.dot(embedding, e) >= SAME_PERSON for e in self.saved)

    def _find(self, embedding):
        for person in self.pending:
            if np.dot(embedding, person["embedding"]) >= SAME_PERSON:
                return person
        return None

    def update(self, frame, results):
        """frame must be the same frame the results came from."""
        now = time.time()

        for result in results:
            face = result["face"]
            embedding = face.normed_embedding
            if result["student_id"] or result["score"] >= THRESHOLD - MARGIN:
                continue
            if self._is_saved(embedding):
                continue

            quality = face_quality(frame, face)
            if quality == 0.0:
                continue

            person = self._find(embedding)
            if person is None:
                person = {"first": now, "hits": 0, "quality": 0.0,
                          "embedding": embedding}
                self.pending.append(person)

            person["hits"] += 1
            person["last"] = now
            if quality > person["quality"]:
                person["quality"] = quality
                person["embedding"] = embedding
                person["image"] = crop_face(frame, face.bbox.astype(int))

        waiting = []
        for person in self.pending:
            ready = (now - person["first"] >= COLLECT_SECONDS
                     and person["hits"] >= MIN_FRAMES)
            if ready:
                add_unknown(self.db, person["image"], person["embedding"],
                            person["quality"])
                self.saved.append(person["embedding"])
                logging.info("Unknown person saved")
            elif now - person["last"] <= LOST_AFTER:
                waiting.append(person)
        self.pending = waiting