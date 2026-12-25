import threading
import time
import cv2


class LatestFrame :
    # Comment: Used to explain specific lines or parts of the code.
    # Docstring: Used to document modules, classes, and functions.
    # Python ignores comments but preserves docstrings for documentation and inspection.
    '''
    Reads the stream in the background and keeps only the latest frame.
    '''

    # __init__ is a special method automatically called when an object is created.
    # It initializes the object's attributes and prepares it for use.
    # It receives the initial values needed to configure the object.
    def __init__(self, url):
        # self refers to the current object (instance) calling the method.
        # It allows methods to access and modify the object's attributes.
        # Python passes self automatically when an instance method is called.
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