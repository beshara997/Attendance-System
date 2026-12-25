import logging

import cv2

from ..config import DATASET_DIR


def load_student_images():
    students_images = {}

    if not DATASET_DIR.exists():
        raise FileNotFoundError(
            f"Dataset directory not found: {DATASET_DIR}"
        )

    for student_dir in sorted(DATASET_DIR.iterdir()):
        if not student_dir.is_dir():
            continue

        images = []

        for image_path in sorted(student_dir.iterdir()):
            if not image_path.is_file():
                continue

            image = cv2.imread(str(image_path)) # image_path is object so we need to convert it ot string

            if image is None:
                logging.warning(
                    "Unable to read image: %s",
                    image_path,
                )
                continue

            images.append(image)

        if images:
            students_images[student_dir.name] = images

            logging.info(
                "%s: %d images loaded",
                student_dir.name,
                len(images),
            )

    return students_images