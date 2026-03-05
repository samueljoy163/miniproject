import sys
sys.stdout.reconfigure(encoding='utf-8')

import cv2
import joblib
import requests
import time
import os

API_SCAN      = "http://localhost:5000/scan"
API_FRUIT     = "http://localhost:5000/add_fruit"
MODEL_PATH    = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fruit_model.pkl")
FRAME_W       = 320
FRAME_H       = 240
TARGET_FPS    = 10
FRAME_DELAY   = 1.0 / TARGET_FPS
PREDICT_EVERY = 10
RESCAN_GAP    = 3.0
FRUIT_GAP     = 3.0

model = None
if os.path.exists(MODEL_PATH):
    model = joblib.load(MODEL_PATH)
    print("[OK] Fruit model loaded")
    from utils import extract_features_from_frame
else:
    print("[WARN] fruit_model.pkl not found - fruit detection disabled")

cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("[ERR] Cannot open camera")
    exit(1)

cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_W)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_H)

detector = cv2.barcode.BarcodeDetector()

MODE             = "barcode"
frame_count      = 0
current_fruit    = "---"
last_fruit_sent  = 0.0
last_scan_time   = {}
last_status      = ""
last_status_time = 0.0
STATUS_DISPLAY   = 2.0


def show_status(msg):
    global last_status, last_status_time
    last_status = msg
    last_status_time = time.time()


def scan_barcode(barcode):
    try:
        res = requests.post(API_SCAN, json={"barcode": barcode}, timeout=3)
        if res.ok:
            data = res.json()
            action = data.get("action", "unknown")
            name = data.get("cart", {}).get(barcode, {}).get("name", barcode) if action == "added" else barcode
            show_status(f"{action.upper()}: {name}")
        else:
            show_status(f"Error: {res.status_code}")
    except Exception as e:
        show_status(f"Connection error: {e}")


def add_fruit(fruit):
    try:
        res = requests.post(API_FRUIT, json={"fruit": fruit}, timeout=3)
        if res.ok:
            item = res.json().get("cart", {}).get(fruit, {})
            show_status(f"ADDED: {fruit} | {item.get('weight', '?')}kg | Rs.{item.get('price', '?')}")
        else:
            show_status(f"Fruit error: {res.status_code}")
    except Exception as e:
        show_status(f"Connection error: {e}")


print("[INFO] b=Barcode  f=Fruit  a=Add fruit  ESC=Quit")

while True:
    t0 = time.time()
    ret, frame = cap.read()
    if not ret:
        break

    frame_count += 1

    if MODE == "barcode":
        retval, decoded_info, _, _ = detector.detectAndDecodeMulti(frame)
        if retval and decoded_info:
            for barcode in decoded_info:
                barcode = barcode.strip()
                if not barcode:
                    continue
                now = time.time()
                if now - last_scan_time.get(barcode, 0) < RESCAN_GAP:
                    continue
                last_scan_time[barcode] = now
                scan_barcode(barcode)
        cv2.putText(frame, "MODE: BARCODE", (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2, cv2.LINE_AA)
        cv2.putText(frame, "Press 'f' for Fruit mode", (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (180, 180, 180), 1, cv2.LINE_AA)

    elif MODE == "fruit":
        if model and frame_count % PREDICT_EVERY == 0:
            current_fruit = model.predict([extract_features_from_frame(frame)])[0]
        cv2.putText(frame, "MODE: FRUIT", (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2, cv2.LINE_AA)
        cv2.putText(frame, f"Detected: {current_fruit}", (10, 45), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2, cv2.LINE_AA)
        cv2.putText(frame, "Press 'a' to add | 'b' for Barcode", (10, FRAME_H - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (180, 180, 180), 1, cv2.LINE_AA)

    if time.time() - last_status_time < STATUS_DISPLAY and last_status:
        cv2.putText(frame, last_status, (10, FRAME_H - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 200, 255), 1, cv2.LINE_AA)

    cv2.rectangle(frame, (0, 0), (FRAME_W, 3), (0, 255, 255) if MODE == "barcode" else (0, 255, 0), -1)
    cv2.imshow("Smart Trolley Scanner", frame)

    key = cv2.waitKey(1) & 0xFF
    if key == 27:
        break
    elif key == ord('b'):
        MODE = "barcode"
        current_fruit = "---"
        show_status("Switched to BARCODE mode")
    elif key == ord('f'):
        if model:
            MODE = "fruit"
            show_status("Switched to FRUIT mode")
        else:
            show_status("Fruit model not found!")
    elif key == ord('a'):
        if MODE == "fruit" and current_fruit != "---":
            now = time.time()
            if now - last_fruit_sent > FRUIT_GAP:
                add_fruit(current_fruit)
                last_fruit_sent = now
            else:
                show_status("Wait before adding again...")
        else:
            show_status("Switch to fruit mode first!")

    elapsed = time.time() - t0
    if FRAME_DELAY - elapsed > 0:
        time.sleep(FRAME_DELAY - elapsed)

cap.release()
cv2.destroyAllWindows()