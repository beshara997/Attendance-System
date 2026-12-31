from ..matching.similarity import find_best_match

class FaceRecognizer :

    def __init__(self, app, known):
        self.app = app
        self.known = known

    def identify(self, frame) :
        faces = self.app.get(frame)

        results = []

        for face in faces :
            student_id, score = find_best_match(
                face.normed_embedding,
                self.known
            )

            results.append({
                "student_id": student_id,
                "score": score,
                "bbox": face.bbox.astype(int).tolist(),
                "face": face,
            })

        return results