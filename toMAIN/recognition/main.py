import logging
import pickle
import time
from concurrent.futures import ThreadPoolExecutor
 
import cv2
 
from toMAIN.database.database import (
    connect,
    create_tables,
    get_present,
    import_dataset,
    mark_attendance,
)
 
from .camera import LatestFrame
from .config import DATASET_DIR, PROJECT_ROOT, STREAM_URL
from .dataset import build_embeddings, load_student_images
from .models import FaceRecognizer, load_model
 
WINDOW = "Attendance"
MIN_HITS = 3  # recognitions needed before marking a student present
 
 
def signature(student_id):
    """Changes when the student's images are added, removed or edited."""
    folder = DATASET_DIR / student_id
    return tuple(sorted((f.name, f.stat().st_mtime) for f in folder.iterdir()))
 
 
def get_embeddings(app, students_images):
    """Compute embeddings only for new or changed students."""
    cache_file = PROJECT_ROOT / "embeddings_cache.pkl"
    cache = {}
    if cache_file.exists():
        cache = pickle.loads(cache_file.read_bytes())
 
    signatures = {sid: signature(sid) for sid in students_images}
    changed = {
        sid: images for sid, images in students_images.items()
        if sid not in cache or cache[sid][0] != signatures[sid]
    }
 
    if changed:
        for sid, embeddings in build_embeddings(app, changed).items():
            cache[sid] = (signatures[sid], embeddings)
 
    cache = {sid: cache[sid] for sid in cache if sid in students_images}
    cache_file.write_bytes(pickle.dumps(cache))
    return {sid: data[1] for sid, data in cache.items()}
 
 
def draw_results(view, results):
    for result in results:
        student_id = result["student_id"]
        score = result["score"]
        x1, y1, x2, y2 = map(int, result["bbox"])
 
        color = (0, 255, 0) if student_id else (0, 0, 255)
        label = f"{student_id or 'Unknown'} {score:.2f}"
 
        cv2.rectangle(view, (x1, y1), (x2, y2), color, 2)
        cv2.putText(view, label, (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
 
 
def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
 
    logging.info("Loading face recognition model...")
    app = load_model()
 
    logging.info("Loading student images...")
    students_images = load_student_images()
 
    logging.info("Building student embeddings...")
    known = get_embeddings(app, students_images)
 
    if not known:
        raise RuntimeError("No valid student embeddings found.")
 
    recognizer = FaceRecognizer(app, known)
 
    db = connect()
    create_tables(db)
    with db:
        import_dataset(db)  # add new students to the database
 
    present = get_present(db)  # already recorded today
    hits = {}
 
    logging.info("Connecting to camera...")
    camera = LatestFrame(STREAM_URL)
 
    cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(WINDOW, 1920, 1080)
 
    pool = ThreadPoolExecutor(max_workers=1)  # runs recognition in background
    job = None
    results = []
    last_frame_id = -1
 
    try:
        logging.info("Face recognition started.")
 
        while True:
            frame = camera.frame
            if frame is None:
                time.sleep(0.01)
                continue
 
            # take the last finished result
            if job is not None and job.done():
                results = job.result()
                job = None
 
                # count each student once per processed frame
                scores = {r["student_id"]: r["score"] for r in results}
                for student_id, score in scores.items():
                    if not student_id or student_id in present:
                        continue
                    hits[student_id] = hits.get(student_id, 0) + 1
                    if hits[student_id] >= MIN_HITS:
                        mark_attendance(db, student_id, score)
                        present.add(student_id)
                        logging.info("Present: %s", student_id)
 
            # start a new recognition only when the model is free
            if job is None and camera.frame_id != last_frame_id:
                last_frame_id = camera.frame_id
                job = pool.submit(recognizer.identify, frame.copy())
 
            view = frame.copy()
            draw_results(view, results)
            cv2.imshow(WINDOW, view)
 
            if cv2.waitKey(10) & 0xFF == ord("q"):
                break
 
    except KeyboardInterrupt:
        logging.info("Stopping recognition...")
 
    finally:
        pool.shutdown()
        camera.stop()
        db.close()
        cv2.destroyAllWindows()
        logging.info("Camera stopped.")
 
 
if __name__ == "__main__":
    main()
 