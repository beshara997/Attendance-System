import time
import cv2

cap = cv2.VideoCapture("http://192.168.1.44:8080/video")
count, start = 0, time.time()

while time.time() - start < 10:
    ok, frame = cap.read()
    if not ok:
        break
    count += 1
    cv2.imshow("test", frame)
    cv2.waitKey(1)

print("FPS:", round(count / (time.time() - start), 1))
if count:
    print("الدقة:", frame.shape)

cap.release()
cv2.destroyAllWindows()