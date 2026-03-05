import sys
sys.stdout.reconfigure(encoding='utf-8')

import cv2
import joblib
from utils import extract_features_from_frame

print("[INFO] Loading model...")
model = joblib.load("fruit_model.pkl")
print("[INFO] ESC to quit")

cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("[ERR] Camera not detected")
    exit(1)

while True:
    ret, frame = cap.read()
    if not ret:
        break

    fruit = model.predict([extract_features_from_frame(frame)])[0]
    cv2.putText(frame, f"Fruit: {fruit}", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
    cv2.imshow("Fruit Detection", frame)

    if cv2.waitKey(1) == 27:
        break

cap.release()
cv2.destroyAllWindows()