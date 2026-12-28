import sys
import time
from datetime import datetime

import cv2

from toMAIN.database.database import add_behavior, connect, load_known

from .config import WINDOW
from .identity import Identifier
from .interaction import Interaction
from .models import FaceRecognizer, load_model as load_face_model
from .phone import Phone
from .talking import Talking
from .tracker import DEVICE, load_model, track_people


def main(video_path):
    video = cv2.VideoCapture(video_path)
    if not video.isOpened():
        sys.exit(f"cannot open: {video_path}")

    model = load_model()

    db = connect()
    known = load_known(db)
    if not known:
        sys.exit("no students in the database")
    identifier = Identifier(FaceRecognizer(load_face_model(), known))

    interaction = Interaction()
    phone = Phone()
    talking = Talking()
    fps = video.get(cv2.CAP_PROP_FPS) or 30
    frame_number = 0
    session = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    saved = {}  # (code, behavior) -> count already in the database

    cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(WINDOW, 1280, 720)

    times = []
    ids = set()

    while True:
        ok, frame = video.read()
        if not ok:
            break

        start = time.perf_counter()
        result = track_people(model, frame)
        times.append((time.perf_counter() - start) * 1000)

        if result.boxes.id is not None:
            ids.update(result.boxes.id.int().tolist())

        if frame_number % 10 == 0:  # face recognition every 10 frames
            identifier.update(frame, result)
        frame_number += 1

        interaction.update(result, identifier.codes, frame_number / fps)
        phone.update(frame, result, identifier.codes, frame_number / fps)
        talking.update(result, identifier.codes, frame_number / fps)

        for behavior, counts in (("phone", phone.counts),
                                 ("talking", talking.counts),
                                 ("interaction", interaction.counts)):
            for code, count in counts.items():
                while saved.get((code, behavior), 0) < count:
                    add_behavior(db, code, behavior, session)
                    saved[(code, behavior)] = saved.get((code, behavior), 0) + 1

        view = result.plot(labels=False)
        if result.boxes.id is not None:
            for track_id, box in zip(result.boxes.id.int().tolist(),
                                     result.boxes.xyxy.int().tolist()):
                code = identifier.codes.get(track_id, "?")
                cv2.putText(view, str(code), (box[0] + 5, box[1] + 40),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 255), 3)

        for x1, y1, x2, y2 in phone.boxes:
            cv2.rectangle(view, (x1, y1), (x2, y2), (0, 0, 255), 3)

        cv2.imshow(WINDOW, view)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    video.release()
    cv2.destroyAllWindows()
    db.close()

    if times:
        times.sort()
        print("device:", "GPU" if DEVICE == 0 else "CPU")
        print(f"median time per frame: {times[len(times) // 2]:.1f} ms")
        print("ids:", sorted(ids))
        print("students:", identifier.codes)
        print("interaction:", interaction.counts)
        print("phone:", phone.counts)
        print("talking:", talking.counts)


if __name__ == "__main__":
    main(sys.argv[1])