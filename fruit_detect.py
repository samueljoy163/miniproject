import sys
sys.stdout.reconfigure(encoding='utf-8')

import cv2
import joblib
import requests
import time
from utils import extract_features_from_frame

API_URL       = "http://localhost:5000/add_fruit"
MODEL_PATH    = "fruit_model.pkl"
FRAME_W       = 320
FRAME_H       = 240
PREDICT_EVERY = 10
MIN_GAP_SEC   = 3.0
FRAME_DELAY   = 1.0 / 10

print("[FRUIT] Loading model...")
model = joblib.load(MODEL_PATH)
print("[FRUIT] Model loaded")

cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("[ERR] Cannot open camera")
    exit(1)

cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_W)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_H)
print("[FRUIT] 'a'=add fruit | ESC=quit")

frame_count   = 0
last_sent_at  = 0.0
current_fruit = "---"

while True:
    t0 = time.time()
    ret, frame = cap.read()
    if not ret:
        break

    frame_count += 1
    if frame_count % PREDICT_EVERY == 0:
        current_fruit = model.predict([extract_features_from_frame(frame)])[0]

    cv2.putText(frame, f"Fruit: {current_fruit}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 220, 0), 2, cv2.LINE_AA)
    cv2.putText(frame, "'a' add | ESC quit", (10, FRAME_H - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200, 200, 200), 1, cv2.LINE_AA)
    cv2.imshow("Fruit Detection", frame)

    key = cv2.waitKey(1) & 0xFF
    if key == 27:
        break
    elif key == ord('a'):
        now = time.time()
        if current_fruit != "---" and (now - last_sent_at) > MIN_GAP_SEC:
            try:
                res = requests.post(API_URL, json={"fruit": current_fruit}, timeout=2)
                print(f"[OK] Added {current_fruit}" if res.ok else f"[ERR] {res.text}")
                last_sent_at = now
            except requests.RequestException as e:
                print(f"[ERR] {e}")

    elapsed = time.time() - t0
    if FRAME_DELAY - elapsed > 0:
        time.sleep(FRAME_DELAY - elapsed)

cap.release()
cv2.destroyAllWindows()