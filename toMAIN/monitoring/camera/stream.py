import logging
import threading
from http.client import HTTPException
from urllib.request import urlopen

import cv2
import numpy as np

from .connect import usb_is_back


class LatestFrame:
    """Reads an MJPEG stream, keeps the latest frame and switches connections."""

    def __init__(self, source):
        # source: a URL, or a function that returns the best URL
        self.dynamic = callable(source)
        self.get_url = source if self.dynamic else lambda: source
        self.url = ""
        self.response = None

        try:
            self.response = self._open()
        except (OSError, HTTPException) as error:
            raise RuntimeError("Unable to open the camera stream") from error

        self.frame = None
        self.frame_id = 0
        self.stopped = threading.Event()
        self.switch = threading.Event()

        self.thread = threading.Thread(target=self._read, daemon=True)
        self.thread.start()
        if self.dynamic:
            threading.Thread(target=self._watch, daemon=True).start()

    def _open(self):
        self.url = self.get_url()
        return urlopen(self.url, timeout=3)

    def _close(self):
        if self.response is not None:
            self.response.close()
            self.response = None

    def _watch(self):
        while not self.stopped.wait(2):
            if "127.0.0.1" not in self.url and usb_is_back():
                self.switch.set()

    def _read(self):
        buffer = b""
        while not self.stopped.is_set():
            try:
                if self.switch.is_set():
                    self.switch.clear()
                    logging.warning("USB is back, switching...")
                    self._close()
                    buffer = b""

                if self.response is None:
                    self.response = self._open()

                chunk = self.response.read1(65536)
                if not chunk:
                    raise OSError("stream closed")
            except (OSError, HTTPException, RuntimeError) as error:
                logging.warning("Stream lost (%s), reconnecting...", error)
                self._close()
                buffer = b""
                self.stopped.wait(1)
                continue

            buffer += chunk

            # keep only the newest complete JPEG
            jpg = None
            while True:
                start = buffer.find(b"\xff\xd8")
                end = buffer.find(b"\xff\xd9", start + 2)
                if start == -1 or end == -1:
                    break
                jpg = buffer[start:end + 2]
                buffer = buffer[end + 2:]

            if jpg is not None:
                frame = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR)
                if frame is not None:
                    self.frame = frame
                    self.frame_id += 1

        self._close()

    def stop(self):
        self.stopped.set()
        self.thread.join(timeout=6)