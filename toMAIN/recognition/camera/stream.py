# import threading
# import time
# import cv2


# class LatestFrame :
#     '''
#     Reads the stream in the background and keeps only the latest frame.
#     '''

#     def __init__(self, url):
#         self.cap = cv2.VideoCapture(url)

#         if not self.cap.isOpened():
#             raise RuntimeError(f'Unable to open STREAM: {url}')

#         self.frame = None
#         self.frame_id = 0
#         self.running = True

#         self.thread = threading.Thread(target=self._read, daemon=True)
#         self.thread.start()

#     def _read(self):
#         while self.running :
#             ok, frame = self.cap.read()

#             if ok :
#                 self.frame = frame
#                 self.frame_id +=1
#             else:
#                 time.sleep(0.05)

#     def stop (self) :
#         self.running = False
#         self.thread.join(timeout=2)
#         self.cap.release()



import logging
import threading
import time
from urllib.request import urlopen

import cv2
import numpy as np


class LatestFrame:
    """Reads an MJPEG stream in the background and keeps only the latest frame."""

    def __init__(self, url):
        self.url = url
        try:
            self.response = self._open()
        except OSError as error:
            raise RuntimeError(f"Unable to open STREAM: {url}") from error

        self.frame = None
        self.frame_id = 0
        self.running = True

        self.thread = threading.Thread(target=self._read, daemon=True)
        self.thread.start()

    def _open(self):
        return urlopen(self.url, timeout=5)

    def _read(self):
        buffer = b""
        while self.running:
            try:
                if self.response is None:
                    self.response = self._open()

                chunk = self.response.read1(65536)
                if not chunk:
                    raise OSError("stream closed")
            except OSError as error:
                logging.warning("Stream lost (%s), reconnecting...", error)
                if self.response is not None:
                    self.response.close()
                self.response = None
                buffer = b""
                time.sleep(1)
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

        if self.response is not None:
            self.response.close()

    def stop(self):
        self.running = False
        self.thread.join(timeout=6)