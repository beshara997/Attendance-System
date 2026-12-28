class Identifier:
    """Link temporary track ids to student codes."""

    def __init__(self, recognizer):
        self.recognizer = recognizer
        self.codes = {}  # track id -> student code

    def update(self, frame, result):
        if result.boxes.id is None:
            return
        ids = result.boxes.id.int().tolist()
        boxes = result.boxes.xyxy.tolist()

        for face in self.recognizer.identify(frame):
            code = face["student_id"]
            if not code:
                continue
            x1, y1, x2, y2 = face["bbox"]
            cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
            inside = [i for i, (left, top, right, bottom) in zip(ids, boxes)
                      if left <= cx <= right and top <= cy <= bottom]
            if len(inside) == 1:  # skip if two students overlap
                self.codes[inside[0]] = code