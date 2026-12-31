import logging
import numpy as np

def build_embeddings(app, students_images):
    known = {}

    for student_id, images in students_images.items():
        embeddings = []

        for image in images :
            faces = app.get(image)

            if len(faces) != 1 :
                continue

            embeddings.append(faces[0].normed_embedding) # normed_embedding for extract the faceprenet

        if embeddings:                      # لو مفيش اي بصمة تم حفظها الطالب مش هتضاف اصلا, الا لو له بصمه واحده على الاقل
            known[student_id] = np.array(embeddings)

        logging.info(
            '%s: %d embeddings generated',
            student_id,
            len(embeddings),
        )
    return known