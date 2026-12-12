import csv
import os
import threading
from datetime import datetime

from config import EVENTS_FILE

_lock = threading.Lock()


def log_event(event_type, who="", details=""):
    """بتضيف سطر في events.csv. أي جزء في المشروع يقدر يناديها."""
    os.makedirs(os.path.dirname(EVENTS_FILE), exist_ok=True)

    with _lock:
        is_new = not os.path.exists(EVENTS_FILE)
        with open(EVENTS_FILE, "a", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            if is_new:
                writer.writerow(["time", "type", "who", "details"])
            writer.writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S"), event_type, who, details])