from .config import HAND_FRAMES, STAND_RISE, STAND_WAIT_SECONDS


class Interaction:
    """Count: hand raised, then stand up."""

    def __init__(self):
        self.hand_frames = {}
        self.waiting = {}  # code -> (shoulder y, shoulder width, time)
        self.counts = {}

    def update(self, result, codes, now):
        if result.boxes.id is None:
            return
        for track_id, points in zip(result.boxes.id.int().tolist(),
                                    result.keypoints.data.tolist()):
            if track_id in codes:
                self._check(codes[track_id], points, now)

    def _check(self, code, points, now):
        nose, left, right = points[0], points[5], points[6]
        if min(left[2], right[2]) < 0.5:  # shoulders not clear
            return
        y = (left[1] + right[1]) / 2
        width = abs(left[0] - right[0])

        hand_up = nose[2] > 0.5 and any(
            wrist[2] > 0.5 and wrist[1] < nose[1]
            for wrist in (points[9], points[10]))
        self.hand_frames[code] = self.hand_frames.get(code, 0) + 1 if hand_up else 0

        if code in self.waiting:
            start_y, start_width, start_time = self.waiting[code]
            if start_y - y > STAND_RISE * start_width:
                self.counts[code] = self.counts.get(code, 0) + 1
                print("interaction:", code, self.counts[code])
                del self.waiting[code]
            elif now - start_time > STAND_WAIT_SECONDS:
                del self.waiting[code]
        elif self.hand_frames[code] >= HAND_FRAMES:
            self.waiting[code] = (y, width, now)