import logging

import cv2

from attendance import Attendance
from camera import LatestFrame
from config import ATTENDANCE_DIR, STREAM_URL, setup_logging
from recognizer import Recognizer, load_known, load_model
from unknown_store import UnknownStore


# ===== DISPLAY =====
def draw(frame, results):
    for (x1, y1, x2, y2), name, score, color in results:
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        cv2.putText(frame, f"{name} {score:.2f}", (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)


def run_camera(app, known, attendance, unknown_store):
    stream = LatestFrame(STREAM_URL)
    recognizer = Recognizer(app, known, attendance, stream, unknown_store)
    try:
        while recognizer.running:
            if stream.frame is not None:
                frame = stream.frame.copy()
                draw(frame, recognizer.results)
                cv2.imshow("camera", frame)

            if cv2.waitKey(30) & 0xFF == ord("q"):
                break
    except KeyboardInterrupt:
        logging.info("اتوقف يدوياً")
    finally:
        recognizer.stop()
        stream.stop()
        cv2.destroyAllWindows()


def main():
    setup_logging()
    logging.info("البرنامج بدأ")

    app = load_model()
    known = load_known(app)
    if not known:
        logging.error("مفيش أي صور صالحة في الـ dataset")
        raise RuntimeError("مفيش أي صور صالحة في الـ dataset")

    attendance = Attendance(known, ATTENDANCE_DIR)
    unknown_store = UnknownStore()
    run_camera(app, known, attendance, unknown_store)
    logging.info("الكشف: %s", attendance.path)


if __name__ == "__main__":
    main()