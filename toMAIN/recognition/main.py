import logging
import time
from concurrent.futures import ThreadPoolExecutor

import cv2

from toMAIN.database.database import (
    connect,
    get_present,
    load_known,
    mark_attendance,
)

from .camera import LatestFrame
from .camera.connect import get_stream_url
from .models import FaceRecognizer, load_model
from .unknown import UnknownManager

WINDOW = "Attendance"
MIN_HITS = 10  # recognitions needed before marking a student present


def draw_results(view, results):
    for result in results:
        student_id = result["student_id"]
        score = result["score"]
        x1, y1, x2, y2 = map(int, result["bbox"])

        color = (0, 255, 0) if student_id else (0, 0, 255)
        label = f"{student_id or 'Unknown'} {score:.2f}"

        cv2.rectangle(view, (x1, y1), (x2, y2), color, 2)
        cv2.putText(view, label, (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )

    logging.info("Loading face recognition model...")
    app = load_model()

    app.models.pop("landmark_3d_68", None)  # only needed for enrollment

    logging.info("Loading students from the database...")
    db = connect()
    known = load_known(db)

    if not known:
        db.close()
        raise RuntimeError("No students in the database. Enroll a student first.")

    recognizer = FaceRecognizer(app, known)
    present = get_present(db)  # already recorded today
    unknowns = UnknownManager(db)
    job_frame = None
    hits = {}

    logging.info("Connecting to camera...")
    camera = LatestFrame(get_stream_url)

    cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(WINDOW, 1920, 1080)

    pool = ThreadPoolExecutor(max_workers=1)  # runs recognition in background
    job = None
    results = []
    last_frame_id = -1

    try:
        logging.info("Face recognition started.")

        while True:
            frame = camera.frame
            if frame is None:
                time.sleep(0.01)
                continue

            # take the last finished result
            if job is not None and job.done():
                results = job.result()
                job = None
                unknowns.update(job_frame, results)
                # count each student once per processed frame
                scores = {r["student_id"]: r["score"] for r in results}
                for student_id, score in scores.items():
                    if not student_id or student_id in present:
                        continue
                    hits[student_id] = hits.get(student_id, 0) + 1
                    if hits[student_id] >= MIN_HITS:
                        mark_attendance(db, student_id, score)
                        present.add(student_id)
                        logging.info("Present: %s", student_id)

            # start a new recognition only when the model is free
            if job is None and camera.frame_id != last_frame_id:
                last_frame_id = camera.frame_id
                job_frame = frame.copy()
                job = pool.submit(recognizer.identify, job_frame)

            view = frame.copy()
            draw_results(view, results)
            cv2.imshow(WINDOW, view)

            if cv2.waitKey(10) & 0xFF == ord("q"):
                break

    except KeyboardInterrupt:
        logging.info("Stopping recognition...")

    finally:
        pool.shutdown()
        camera.stop()
        db.close()
        cv2.destroyAllWindows()
        logging.info("Camera stopped.")


if __name__ == "__main__":
    main()