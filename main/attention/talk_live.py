import time

import cv2
from ultralytics import YOLO

from pose_live import POSE_MODEL, TURN_LIMIT, head_turn
from camera import LatestFrame
from config import STREAM_URL
from detector import CONFIDENCE

TALK_SECONDS = 3
GRACE_SECONDS = 0.5
MAX_GAP = 3.0


def get_people(result):
    people = []
    if result.boxes.id is None:
        return people

    for i, box in enumerate(result.boxes):
        points = result.keypoints.xy[i]
        conf = result.keypoints.conf[i]
        turn = head_turn(points, conf)
        if turn is None:
            continue
        people.append({
            "id": int(box.id[0]),
            "x": float((points[5][0] + points[6][0]) / 2),
            "width": float(abs(points[5][0] - points[6][0])),
            "turn": turn,
            "box": box.xyxy[0].int().tolist(),
        })
    return sorted(people, key=lambda p: p["x"])


def looking_at_each_other(left, right):
    average_width = (left["width"] + right["width"]) / 2
    close = right["x"] - left["x"] < MAX_GAP * average_width
    return close and left["turn"] > TURN_LIMIT and right["turn"] < -TURN_LIMIT


def update_pairs(pairs, people, now):
    for left, right in zip(people, people[1:]):
        if looking_at_each_other(left, right):
            key = tuple(sorted((left["id"], right["id"])))
            pair = pairs.setdefault(key, {"start": now, "last": now, "reported": False})
            pair["last"] = now

    for key in list(pairs):
        if now - pairs[key]["last"] > GRACE_SECONDS:
            del pairs[key]


def center(box):
    x1, y1, x2, y2 = box
    return (x1 + x2) // 2, (y1 + y2) // 2


def main():
    model = YOLO(str(POSE_MODEL))
    stream = LatestFrame(STREAM_URL)
    pairs = {}
    last_id = 0

    try:
        while True:
            if stream.frame_id != last_id:
                last_id = stream.frame_id
                result = model.track(stream.frame.copy(), persist=True,
                                     conf=CONFIDENCE, verbose=False)[0]
                output = result.plot()
                people = get_people(result)
                now = time.time()
                update_pairs(pairs, people, now)

                by_id = {p["id"]: p for p in people}
                for (a, b), pair in pairs.items():
                    if now - pair["start"] < TALK_SECONDS or a not in by_id or b not in by_id:
                        continue
                    point_a = center(by_id[a]["box"])
                    point_b = center(by_id[b]["box"])
                    cv2.line(output, point_a, point_b, (0, 0, 255), 4)
                    cv2.putText(output, "TALK", point_a,
                                cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)
                    if not pair["reported"]:
                        print(f"محادثة محتملة بين {a} و {b}")
                        pair["reported"] = True

                cv2.imshow("talk", output)

            if cv2.waitKey(10) & 0xFF == ord("q"):
                break
    finally:
        stream.stop()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()