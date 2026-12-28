"""Choose the camera connection (USB or Wi-Fi) from config.py."""

import logging
import subprocess
from urllib.request import urlopen

from ..config import (
    CAMERA_MODE,
    CAMERA_PORT,
    CAMERA_QUALITY,
    CAMERA_RESOLUTION,
    WIFI_IP,
)


def _reachable(base):
    try:
        with urlopen(base + "/", timeout=3):
            return True
    except OSError:
        return False


def _usb_url():
    """Forward the port over the cable. Return None if USB does not work."""
    port = f"tcp:{CAMERA_PORT}"
    try:
        subprocess.run(["adb", "forward", port, port],
                       check=True, capture_output=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None

    base = f"http://127.0.0.1:{CAMERA_PORT}"
    return base if _reachable(base) else None


def _wifi_url():
    base = f"http://{WIFI_IP}:{CAMERA_PORT}"
    return base if _reachable(base) else None


def _apply_settings(base):
    settings = {"video_size": CAMERA_RESOLUTION, "quality": CAMERA_QUALITY}
    for name, value in settings.items():
        try:
            with urlopen(f"{base}/settings/{name}?set={value}", timeout=3):
                pass
        except OSError as error:
            logging.warning("Could not set %s: %s", name, error)


def get_stream_url():
    options = {"usb": [_usb_url], "wifi": [_wifi_url],
               "auto": [_usb_url, _wifi_url]}
    if CAMERA_MODE not in options:
        raise ValueError(f"CAMERA_MODE must be one of {list(options)}")

    for connect in options[CAMERA_MODE]:
        base = connect()
        if base:
            _apply_settings(base)
            url = f"{base}/video"
            logging.info("Camera: %s", url)
            return url

    raise RuntimeError(f"Camera not found (mode: {CAMERA_MODE}). "
                       "Is IP Webcam running?")

def usb_is_back():
    """True if we are in auto mode and the cable works again."""
    return CAMERA_MODE == "auto" and _usb_url() is not None