import numpy as np
from ..config import THRESHOLD

def cosine_similarity(embedding1, embedding2) :
    embedding1 = np.asarray(embedding1)     # ensure that the array is numpy array
    embedding2 = np.asarray(embedding2)

    return float(
        np.dot(embedding1, embedding2)
        / (
            np.linalg.norm(embedding1) * np.linalg.norm(embedding2)
        )
    )

def find_best_match(embedding, known):
    best_student = None
    best_score = -1.0

    for student_id, embeddings in known.items():
        for one_embedding in embeddings:
            score = cosine_similarity(embedding, one_embedding)

            if score > best_score :
                best_score = score
                best_student = student_id

    if best_score < THRESHOLD :
        return None, best_score

    return best_student, best_score
        