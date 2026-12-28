from .config import ACTION_SECONDS, HEAD_TURN, MAX_GAP_SECONDS


def head_turn(points):
    """Sideways head turn relative to shoulder width, or None if not clear."""
    nose, left, right = points[0], points[5], points[6]
    ears = [p[0] for p in (points[3], points[4]) if p[2] > 0.5]
    if not ears or min(nose[2], left[2], right[2]) < 0.5:
        return None
    width = max(abs(left[0] - right[0]), 1)
    return abs(nose[0] - sum(ears) / len(ears)) / width


class Talking:
    """Count +1 for every full period of a student's head being turned."""

    def __init__(self):
        self.timers = {}  # code -> [start, last seen, counted]
        self.counts = {}

    def update(self, result, codes, now):
        if result.boxes.id is None:
            return
        for track_id, points in zip(result.boxes.id.int().tolist(),
                                    result.keypoints.data.tolist()):
            turn = head_turn(points)
            if track_id in codes and turn is not None and turn > HEAD_TURN:
                self._count(codes[track_id], now)

    def _count(self, code, now):
        timer = self.timers.get(code)
        if timer is None or now - timer[1] > MAX_GAP_SECONDS:
            timer = self.timers[code] = [now, now, 0]
        timer[1] = now
        full = int((now - timer[0]) // ACTION_SECONDS)
        if full > timer[2]:
            self.counts[code] = self.counts.get(code, 0) + full - timer[2]
            timer[2] = full
            print("talking:", code, self.counts[code])