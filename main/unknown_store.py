import logging
import os
import time

import cv2
import numpy as np

from config import (UNKNOWN_CANDIDATE_TTL, UNKNOWN_DIR, UNKNOWN_MATCH,
                    UNKNOWN_MAX_IMAGES, UNKNOWN_MIN_FRAMES, UNKNOWN_SAVE_EVERY)
from events import log_event


class UnknownStore:
    """بيجمّع الوشوش الغريبة، كل شخص في فولدر، وبينبّه الأدمن مرة واحدة لكل شخص."""

    def __init__(self):
        os.makedirs(UNKNOWN_DIR, exist_ok=True)
        self.people = []
        self.next_id = self._find_next_id()

    def _find_next_id(self):
        numbers = [int(name.split("_")[1]) for name in os.listdir(UNKNOWN_DIR)
                   if name.startswith("unknown_") and name.split("_")[1].isdigit()]
        return max(numbers, default=0) + 1

    def update(self, frame, faces):
        """faces: قايمة [(embedding, bbox)] للوشوش اللي النظام قال عليها unknown."""
        now = time.time()
        self._forget_old(now)

        for embedding, bbox in faces:
            person = self._find(embedding) or self._new(embedding)
            person["hits"] += 1
            person["last_seen"] = now
            person["sum"] += embedding

            if not person["folder"]:
                if person["hits"] >= UNKNOWN_MIN_FRAMES:
                    self._confirm(person, frame, bbox, now)
            elif person["saved"] < UNKNOWN_MAX_IMAGES and now - person["last_save"] >= UNKNOWN_SAVE_EVERY:
                self._save_crop(person, frame, bbox, now)

    def _find(self, embedding):
        best, best_score = None, UNKNOWN_MATCH
        for person in self.people:
            mean = person["sum"] / np.linalg.norm(person["sum"])
            score = float(embedding @ mean)
            if score >= best_score:
                best, best_score = person, score
        return best

    def _new(self, embedding):
        person = {"sum": np.zeros_like(embedding), "hits": 0, "last_seen": 0.0,
                  "folder": None, "saved": 0, "last_save": 0.0}
        self.people.append(person)
        return person

    def _forget_old(self, now):
        # المرشح اللي ماتأكدش واختفى بنمسحه عشان القايمة متكبرش
        self.people = [p for p in self.people
                       if p["folder"] or now - p["last_seen"] < UNKNOWN_CANDIDATE_TTL]

    def _confirm(self, person, frame, bbox, now):
        label = f"unknown_{self.next_id:03d}"
        self.next_id += 1
        person["folder"] = os.path.join(UNKNOWN_DIR, label)
        os.makedirs(person["folder"], exist_ok=True)

        self._save_crop(person, frame, bbox, now)
        log_event("unknown_person", label, person["folder"])
        logging.warning("شخص غريب: %s | الصور في: %s", label, person["folder"])

    def _save_crop(self, person, frame, bbox, now):
        x1, y1, x2, y2 = bbox
        pad = int(0.3 * (x2 - x1))
        h, w = frame.shape[:2]
        crop = frame[max(0, y1 - pad):min(h, y2 + pad), max(0, x1 - pad):min(w, x2 + pad)]
        if crop.size == 0:
            return

        path = os.path.join(person["folder"], f"{person['saved'] + 1}.jpg")
        cv2.imwrite(path, crop)
        person["saved"] += 1
        person["last_save"] = now