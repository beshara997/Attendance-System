"""Enroll a new student: 3 spots x 3 poses = 9 images, saved in the database."""

import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

import cv2

from toMAIN.database.database import add_student, connect, student_exists

from ..camera import LatestFrame
from ..camera.connect import get_stream_url
from ..models import load_model

# ---------- settings ----------
SPOTS = 3
POSES = ["front", "right", "left"]
PROMPTS = {"front": "Front", "right": "Right", "left": "Left"}

MIN_DET_SCORE = 0.7
MIN_FACE_WIDTH = 40
MIN_SHARPNESS = 20.0
FRONT_MAX_YAW = 10
SIDE_MIN_YAW = 15
SIDE_MAX_YAW = 45

DELAY_AFTER_PROMPT = 1.0
BEST_WINDOW = 1.0
CHECK_EVERY = 0.1   # the GPU is fast enough
TIMEOUT = 10.0


WINDOW = "Enrollment"
POOL = ThreadPoolExecutor(max_workers=1)

# reason -> (spoken word, text on screen)
REASONS = {
    "no_frame": ("Camera", "No camera frame"),
    "no_face": ("Face", "No face"),
    "many_faces": ("Alone", "More than one face"),
    "low_score": ("Unclear", "Low detection score"),
    "small": ("Closer", "Face too small"),
    "blurry": ("Still", "Blurry"),
    "pose": ("Turn", "Wrong angle"),
}


SPEAKER = ThreadPoolExecutor(max_workers=1)


def say(text):
    try:
        subprocess.run(["espeak-ng", "-v", "en", "-s", "140", text], check=False)
    except FileNotFoundError:
        print("espeak-ng is not installed (no sound).")


def speak(text):
    print(text)
    SPEAKER.submit(say, text)

def show(camera, message):
    frame = camera.frame
    if frame is not None:
        view = frame.copy()
        cv2.putText(view, message, (20, 40), cv2.FONT_HERSHEY_SIMPLEX,
                    1.0, (0, 255, 0), 2)
        cv2.imshow(WINDOW, view)

    key = cv2.waitKey(10) & 0xFF
    if key == ord("q"):
        raise KeyboardInterrupt
    return key


def wait_seconds(camera, seconds, message):
    end = time.time() + seconds
    while time.time() < end:
        show(camera, message)


def wait_for_space(camera, message):
    while show(camera, message) != ord(" "):
        pass


def check_frame(app, frame, pose, right_sign):
    """Return (reason, sharpness, yaw). reason is None if the frame is good."""
    faces = app.get(frame)
    if len(faces) == 0:
        return "no_face", 0.0, 0.0
    if len(faces) > 1:
        return "many_faces", 0.0, 0.0

    face = faces[0]
    if face.det_score < MIN_DET_SCORE:
        return "low_score", 0.0, 0.0

    x1, y1, x2, y2 = face.bbox.astype(int)
    if x2 - x1 < MIN_FACE_WIDTH:
        return "small", 0.0, 0.0

    crop = frame[max(y1, 0):y2, max(x1, 0):x2]
    if crop.size == 0:
        return "no_face", 0.0, 0.0

    gray = cv2.cvtColor(cv2.resize(crop, (112, 112)), cv2.COLOR_BGR2GRAY)
    sharpness = cv2.Laplacian(gray, cv2.CV_64F).var()
    if sharpness < MIN_SHARPNESS:
        return "blurry", sharpness, 0.0

    yaw = float(face.pose[1])  # pose = [pitch, yaw, roll]
    if pose == "front":
        ok = abs(yaw) <= FRONT_MAX_YAW
    else:
        ok = SIDE_MIN_YAW <= abs(yaw) <= SIDE_MAX_YAW
        if ok and pose == "left" and right_sign is not None:
            ok = (yaw > 0) != (right_sign > 0)

    return (None if ok else "pose"), sharpness, yaw


def capture_pose(app, camera, pose, right_sign):
    """Keep asking until a good frame is found. Return (frame, yaw)."""
    speak(PROMPTS[pose])

    while True:
        wait_seconds(camera, DELAY_AFTER_PROMPT, f"{pose}: get ready")

        deadline = time.time() + TIMEOUT
        window_end = None
        best_frame, best_sharpness, best_yaw = None, 0.0, 0.0
        reason = "no_frame"
        last_id = -1
        job, job_frame = None, None
        last_check = 0.0

        while time.time() < (window_end or deadline):
            show(camera, f"{pose}: {REASONS[reason][1] if reason else 'OK'}")

            if job is None and time.time() - last_check >= CHECK_EVERY:
                frame_id = camera.frame_id
                frame = camera.frame
                if frame is None or frame_id == last_id:
                    continue
                last_id = frame_id
                last_check = time.time()
                job_frame = frame.copy()
                job = POOL.submit(check_frame, app, job_frame, pose, right_sign)
            elif job is not None and job.done():
                reason, sharpness, yaw = job.result()
                job = None
                if reason is None:
                    if window_end is None:
                        window_end = time.time() + BEST_WINDOW
                    if sharpness > best_sharpness:
                        best_frame, best_sharpness, best_yaw = job_frame, sharpness, yaw

        if best_frame is not None:
            return best_frame, best_yaw

        speak(REASONS[reason][0])
        speak(PROMPTS[pose])


def ask_student(db):
    while True:
        code = input("Student code (example 005_ahmed): ").strip()
        if not re.fullmatch(r"[A-Za-z0-9_-]+", code):
            print("Use English letters, numbers, _ or - only.")
        elif student_exists(db, code):
            print("This student already exists.")
        else:
            break

    name = input("Name: ").strip()
    phone = input("Phone: ").strip()
    department = input("Department: ").strip()

    year = input("Year (number): ").strip()
    while not year.isdecimal():
        year = input("Year must be a number: ").strip()

    return code, name, phone, department, int(year)


def main():
    db = connect()
    student = ask_student(db)

    app = load_model()

    camera = LatestFrame(get_stream_url())
    photos = []

    try:
        for spot in range(1, SPOTS + 1):
            speak(f"Spot {spot}")
            wait_for_space(camera, f"Spot {spot}: press SPACE (q = quit)")

            right_sign = None
            for pose in POSES:
                frame, yaw = capture_pose(app, camera, pose, right_sign)
                if pose == "right":
                    right_sign = yaw

                job = POOL.submit(app.get, frame)
                while not job.done():
                    show(camera, "Processing...")
                face = job.result()[0]

                photos.append((frame, face.normed_embedding))
                speak("Done")


        add_student(db, *student, photos)
        speak("Finished")

    except KeyboardInterrupt:
        print("Enrollment cancelled, nothing was saved.")

    finally:
        camera.stop()
        cv2.destroyAllWindows()
        db.close()


if __name__ == "__main__":
    main()