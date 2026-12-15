from pathlib import Path

from ultralytics import YOLO

# ===== SETTINGS =====
PROJECT_DIR = Path(__file__).resolve().parents[2]
MODEL_PATH = PROJECT_DIR / "models" / "yolo26n.pt"
IMAGE_PATH = PROJECT_DIR / "test" / "phone.jpg"
RESULT_PATH = PROJECT_DIR / "test" / "phone_result.jpg"
PHONE_CLASS = 67
CONFIDENCE = 0.4


def detect_phone(model, image_path):
    results = model(str(image_path), classes=[PHONE_CLASS], conf=CONFIDENCE)
    return results[0]


def main():
    if not IMAGE_PATH.exists():
        print("الصورة مش موجودة:", IMAGE_PATH)
        return

    model = YOLO(str(MODEL_PATH))
    result = detect_phone(model, IMAGE_PATH)

    print("عدد الموبايلات:", len(result.boxes))
    for box in result.boxes:
        x1, y1, x2, y2 = box.xyxy[0].int().tolist()
        confidence = float(box.conf[0])
        print(f"ثقة {confidence:.2f} | من ({x1}, {y1}) لـ ({x2}, {y2})")

    result.save(filename=str(RESULT_PATH))


if __name__ == "__main__":
    main()