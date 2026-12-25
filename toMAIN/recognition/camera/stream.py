import threading
import time
import cv2


class LatestFrame :
    '''
    Reads the stream in the background and keeps only the latest frame.
    '''

    def __init__(self, url):
        self.cap = cv2.VideoCapture(url)

        if not self.cap.isOpened():
            raise RuntimeError(f'Unable to open STREAM: {url}')

        self.frame = None
        self.frame_id = 0
        self.running = True

        self.thread = threading.Thread(target=self._read, daemon=True)
        self.thread.start()

    def _read(self):
        while self.running :
            ok, frame = self.cap.read()

            if ok :
                self.frame = frame
                self.frame_id +=1
            else:
                time.sleep(0.05)

    def stop (self) :
        self.running = False
        self.thread.join(timeout=2)
        self.cap.release()