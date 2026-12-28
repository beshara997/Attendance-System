import logging
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import cv2

from toMAIN.database.database import add_behavior, connect, load_known

from .camera import LatestFrame
from .camera.connect import get_stream_url
from .config import WINDOW
from .identity import Identifier
from .interaction import Interaction
from .models import FaceRecognizer, load_model as load_face_model
from .phone import Phone
from .talking import Talking
from .tracker import load_model, track_people


def draw_results(result, codes, phone_boxes):
    view = result.plot(labels=False)
    if result.boxes.id is not None:
        for track_id, box in zip(result.boxes.id.int().tolist(),
                                 result.boxes.xyxy.int().tolist()):
            cv2.putText(view, str(codes.get(track_id, "?")),
                        (box[0] + 5, box[1] + 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 255), 3)
    for x1, y1, x2, y2 in phone_boxes:
        cv2.rectangle(view, (x1, y1), (x2, y2), (0, 0, 255), 3)
    return view


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )

    logging.info("Loading students from the database...")
    db = connect()
    known = load_known(db)
    if not known:
        db.close()
        raise RuntimeError("No students in the database. Enroll a student first.")

    logging.info("Loading models...")
    model = load_model()
    identifier = Identifier(FaceRecognizer(load_face_model(), known))
    interaction = Interaction()
    phone = Phone()
    talking = Talking()

    session = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    saved = {}  # (code, behavior) -> count already in the database

    logging.info("Connecting to camera...")
    camera = LatestFrame(get_stream_url)

    cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(WINDOW, 1280, 720)

    pool = ThreadPoolExecutor(max_workers=1)  # face recognition in background
    job = None
    last_frame_id = -1

    try:
        logging.info("Monitoring started.")

        while True:
            frame = camera.frame
            if frame is None or camera.frame_id == last_frame_id:
                time.sleep(0.01)
            else:
                last_frame_id = camera.frame_id
                frame = frame.copy()
                now = time.monotonic()
                result = track_people(model, frame)

                if job is None or job.done():
                    if job is not None:
                        job.result()  # show errors from the background thread
                    job = pool.submit(identifier.update, frame, result)

                interaction.update(result, identifier.codes, now)
                phone.update(frame, result, identifier.codes, now)
                talking.update(result, identifier.codes, now)

                for behavior, counts in (("phone", phone.counts),
                                         ("talking", talking.counts),
                                         ("interaction", interaction.counts)):
                    for code, count in counts.items():
                        while saved.get((code, behavior), 0) < count:
                            add_behavior(db, code, behavior, session)
                            saved[(code, behavior)] = saved.get((code, behavior), 0) + 1

                cv2.imshow(WINDOW, draw_results(result, identifier.codes,
                                                phone.boxes))

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    except KeyboardInterrupt:
        logging.info("Stopping monitoring...")

    finally:
        pool.shutdown()
        camera.stop()
        db.close()
        cv2.destroyAllWindows()
        logging.info("Camera stopped.")


if __name__ == "__main__":
    main()