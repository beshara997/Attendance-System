import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cv2
from ultralytics import YOLO

from camera import LatestFrame
from config import STREAM_URL
from detector import CONFIDENCE, PROJECT_DIR

POSE_MODEL = PROJECT_DIR / "models" / "yolo26n-pose.pt"
KP_CONF = 0.5
TURN_LIMIT = 0.2


def hand_up(points, conf):
    for shoulder, wrist in [(5, 9), (6, 10)]:
        if conf[shoulder] > KP_CONF and conf[wrist] > KP_CONF:
            if points[wrist][1] < points[shoulder][1]:
                return True
    return False


def head_turn(points, conf):
    if min(conf[0], conf[5], conf[6]) < KP_CONF:
        return None
    middle = (points[5][0] + points[6][0]) / 2
    width = abs(points[5][0] - points[6][0])
    if width == 0:
        return None
    return float((points[0][0] - middle) / width)


def main():
    model = YOLO(str(POSE_MODEL))
    stream = LatestFrame(STREAM_URL)
    last_id = 0

    try:
        while True:
            if stream.frame_id != last_id:
                last_id = stream.frame_id
                result = model(stream.frame.copy(), conf=CONFIDENCE, verbose=False)[0]
                output = result.plot()

                for i, box in enumerate(result.boxes):
                    points = result.keypoints.xy[i]
                    conf = result.keypoints.conf[i]

                    text = "HAND UP " if hand_up(points, conf) else ""
                    ratio = head_turn(points, conf)
                    if ratio is not None:
                        if ratio > TURN_LIMIT:
                            side = "RIGHT"
                        elif ratio < -TURN_LIMIT:
                            side = "LEFT"
                        else:
                            side = "FRONT"
                        text += f"{side} {ratio:.2f}"

                    x1, y1 = box.xyxy[0].int().tolist()[:2]
                    cv2.putText(output, text, (x1, y1 + 30),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)

                cv2.imshow("pose", output)

            if cv2.waitKey(10) & 0xFF == ord("q"):
                break
    finally:
        stream.stop()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()