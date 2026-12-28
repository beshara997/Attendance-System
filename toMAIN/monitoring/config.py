"""Settings for behaviour monitoring only."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# display
WINDOW = "Monitoring"

# camera
CAMERA_MODE = "auto"          # "auto" | "usb" | "wifi"
WIFI_IP = "192.168.1.128"     # العنوان اللي IP Webcam بيعرضه
CAMERA_PORT = 8080
CAMERA_RESOLUTION = "1280x720"
CAMERA_QUALITY = 50           # 0 - 100

# person tracking
MODEL_NAME = str(PROJECT_ROOT / "models" / "yolo26n-pose.pt")
IMG_SIZE = 640
TRACKER = "bytetrack.yaml"

# behaviour counting
ACTION_SECONDS = 7    # +1 for every full 10 seconds of phone or talking
MAX_GAP_SECONDS = 2    # a shorter detection gap does not reset the timer

# face recognition
FACE_MODEL_NAME = "buffalo_l"
MODEL_ROOT = PROJECT_ROOT
ALLOWED_MODULED = ["detection", "recognition"]
PROVIDERS = ["CUDAExecutionProvider", "CPUExecutionProvider"]
DET_SIZE = (640, 640)
THRESHOLD = 0.4

# interaction
HAND_FRAMES = 5            # frames the hand must stay up
STAND_WAIT_SECONDS = 10    # time allowed to stand after raising the hand
STAND_RISE = 0.6           # shoulders rise, as a fraction of shoulder width

# phone
PHONE_MODEL_NAME = str(PROJECT_ROOT / "models" / "yolo26n.pt")
PHONE_CLASS = 67           # "cell phone" in COCO
PHONE_CONF = 0.25
PHONE_IMG_SIZE = 960       # phones are small
PHONE_DISTANCE = 0.35      # max wrist distance, fraction of person box width

PHONE_CONF = 0.15
PHONE_IMG_SIZE = 1280
PHONE_DISTANCE = 0.5

# side talk
HEAD_TURN = 0.15       # nose offset from ears, fraction of shoulder width
TALK_DISTANCE = 3.0    # max distance between heads, in shoulder widths