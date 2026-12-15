import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cv2
from ultralytics import YOLO

from camera import LatestFrame
from config import STREAM_URL
from detector import CONFIDENCE, MODEL_PATH, PHONE_CLASS

PERSON_CLASS = 0


def main():
    model = YOLO(str(MODEL_PATH))
    stream = LatestFrame(STREAM_URL)
    last_id = 0

    try:
        while True:
            if stream.frame_id != last_id:
                last_id = stream.frame_id
                frame = stream.frame.copy()
                result = model(frame, classes=[PERSON_CLASS, PHONE_CLASS],
                               conf=CONFIDENCE, verbose=False)[0]
                cv2.imshow("phones", result.plot())

            if cv2.waitKey(10) & 0xFF == ord("q"):
                break
    finally:
        stream.stop()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()