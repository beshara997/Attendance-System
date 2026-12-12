import logging
import os
import threading
import time

import cv2
from insightface.app import FaceAnalysis

from config import DATASET, DET_SIZE, PROJECT_DIR, THRESHOLD


# ===== MODEL =====
# موديل متدرب جاهز بيشتغل على المعالج. بيلاقي الوش وبيحوله لـ embedding.
# det_size هو مقاس الصورة اللي بيدور فيها على الوشوش (الصورة بتتصغر ليه).
def load_model():
    app = FaceAnalysis(
        name="buffalo_l",
        root=PROJECT_DIR,
        providers=["CPUExecutionProvider"],
        allowed_modules=["detection", "recognition"],
    )
    app.prepare(ctx_id=0, det_size=DET_SIZE)
    return app


# ===== KNOWN STUDENTS =====
# بيقرا صور الداتا سيت، وكل فولدر = طالب، ويطلع embeddings لكل صورة.
def load_known(app):
    known = {}
    for student in sorted(os.listdir(DATASET)):
        folder = os.path.join(DATASET, student)
        if not os.path.isdir(folder):
            continue

        embeddings = []
        for image_name in sorted(os.listdir(folder)):
            path = os.path.join(folder, image_name)
            image = cv2.imread(path)
            if image is None:
                logging.warning("الصورة متقرتش: %s", path)
                continue

            faces = app.get(image)
            if len(faces) != 1:
                logging.warning("اتخطت (عدد الوشوش %d): %s", len(faces), path)
                continue

            embeddings.append(faces[0].normed_embedding)

        if embeddings:
            known[student] = embeddings
            logging.info("%s: %d صورة", student, len(embeddings))

    return known


# بيقارن embedding وش بكل الطلاب المعروفين ويرجع أقرب طالب ودرجة الشبه.
# (قرار "معروف ولا unknown" بياخده اللي بينادي عليها حسب THRESHOLD)
def identify(embedding, known):
    scores = {name: max(embedding @ ref for ref in refs) for name, refs in known.items()}
    best = max(scores, key=scores.get)
    return best, scores[best]


# ===== RECOGNITION =====
class Recognizer:
    """بيشغل التعرف في الخلفية عشان العرض ميقفش."""

    def __init__(self, app, known, attendance, stream, unknown_store=None):
        self.app = app
        self.known = known
        self.attendance = attendance
        self.stream = stream
        self.unknown_store = unknown_store
        self.results = []  # [(المربع, الاسم, الدرجة, اللون)]
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self):
        last_id = 0
        try:
            while self.running:
                # منعالجش نفس الفريم مرتين
                if self.stream.frame_id == last_id:
                    time.sleep(0.01)
                    continue
                last_id = self.stream.frame_id
                self._process(self.stream.frame.copy())
        except Exception:
            logging.exception("التعرف وقف بسبب خطأ")
            self.running = False

    def _process(self, frame):
        seen = {}
        unknowns = []
        results = []

        for face in self.app.get(frame):
            name, score = identify(face.normed_embedding, self.known)
            if score >= THRESHOLD:
                seen[name] = score
                color = (0, 255, 0)
            else:
                name, color = "unknown", (0, 0, 255)
                unknowns.append((face.normed_embedding, face.bbox.astype(int)))
            results.append((face.bbox.astype(int), name, score, color))

        self.results = results
        self.attendance.update(seen)
        if self.unknown_store:
            self.unknown_store.update(frame, unknowns)

    def stop(self):
        self.running = False
        self.thread.join()