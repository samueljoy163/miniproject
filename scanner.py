"""
scanner.py - Combined Barcode + Fruit Detection
Single camera, single script.

Controls:
  Press 'b' -> Barcode mode
  Press 'f' -> Fruit mode
  Press 'a' -> Add detected fruit
  Press ESC -> Quit
"""

import sys
sys.stdout.reconfigure(encoding='utf-8')

import cv2
import joblib
import requests
import time
import os
import numpy as np

# -----------------------------------------------
# CONFIG
# -----------------------------------------------
API_SCAN      = "http://localhost:5000/scan"
API_FRUIT     = "http://localhost:5000/add_fruit"
MODEL_PATH    = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fruit_model.pkl")
FRAME_W       = 320
FRAME_H       = 240
TARGET_FPS    = 10
FRAME_DELAY   = 1.0 / TARGET_FPS
PREDICT_EVERY = 8
RESCAN_GAP    = 3.0
FRUIT_GAP     = 3.0

# Fruit classes — background is not a fruit
NON_FRUIT_CLASSES = {"background", "bg", "none", "other"}

# Confirmation buffer — fruit must appear in X consecutive predictions
CONFIRM_COUNT = 10

# -----------------------------------------------
# LOAD MODEL
# -----------------------------------------------
model        = None
model_labels = []

if os.path.exists(MODEL_PATH):
    print("[OK] Loading fruit model...")
    model = joblib.load(MODEL_PATH)

    # Get class labels from model
    if hasattr(model, 'classes_'):
        model_labels = list(model.classes_)
    elif hasattr(model, 'named_steps'):
        last = list(model.named_steps.values())[-1]
        if hasattr(last, 'classes_'):
            model_labels = list(last.classes_)

    print(f"[OK] Model loaded | Classes: {model_labels}")
else:
    print("[WARN] fruit_model.pkl not found - fruit detection disabled")

if model:
    from utils import extract_features_from_frame

# -----------------------------------------------
# CAMERA
# -----------------------------------------------
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("[ERR] Cannot open camera")
    exit(1)

cap.set(cv2.CAP_PROP_FRAME_WIDTH,  FRAME_W)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_H)
print(f"[OK] Camera opened @ {FRAME_W}x{FRAME_H}")

detector = cv2.barcode.BarcodeDetector()

# -----------------------------------------------
# STATE
# -----------------------------------------------
MODE             = "barcode"
frame_count      = 0
current_fruit    = "No Fruit Detected"
confirm_buffer   = []
last_fruit_sent  = 0.0
last_scan_time   = {}
last_status      = ""
last_status_time = 0.0
STATUS_DISPLAY   = 2.5

def show_status(msg):
    global last_status, last_status_time
    last_status      = msg
    last_status_time = time.time()
    print(f"[STATUS] {msg}")

# -----------------------------------------------
# API
# -----------------------------------------------
def scan_barcode(barcode):
    try:
        res = requests.post(API_SCAN, json={"barcode": barcode}, timeout=3)
        if res.ok:
            data   = res.json()
            action = data.get("action", "unknown")
            cart   = data.get("cart", {})
            name   = cart.get(barcode, {}).get("name", barcode) if action == "added" else barcode
            show_status(f"{action.upper()}: {name}")
        else:
            show_status(f"Error {res.status_code}")
    except Exception as e:
        show_status("Connection error")
        print(f"[ERR] {e}")

def add_fruit_to_cart(fruit):
    try:
        res = requests.post(API_FRUIT, json={"fruit": fruit}, timeout=3)
        if res.ok:
            data   = res.json()
            cart   = data.get("cart", {})
            item   = cart.get(fruit, {})
            price  = item.get("price", "?")
            weight = item.get("weight", "?")
            show_status(f"ADDED: {fruit} | {weight}kg | Rs.{price}")
        else:
            error_msg = res.json().get("error", res.status_code)
            show_status(f"Error: {error_msg}")
            print(f"[ERR] {res.status_code}: {res.text}")
            print(f"[HINT] Make sure '{fruit}' is in FRUIT_PRICE in app.py")
    except Exception as e:
        show_status("Connection error")
        print(f"[ERR] {e}")

# -----------------------------------------------
# MAIN LOOP
# -----------------------------------------------
print("\n[INFO] Controls:")
print("  b = Barcode mode")
print("  f = Fruit mode")
print("  a = Add fruit to cart")
print("  ESC = Quit\n")

while True:
    t0 = time.time()

    ret, frame = cap.read()
    if not ret:
        break

    frame_count += 1

    # -----------------------------------------------
    # BARCODE MODE
    # -----------------------------------------------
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
                print(f"\n[SCAN] Barcode: {barcode}")
                scan_barcode(barcode)

        cv2.rectangle(frame, (0, 0), (FRAME_W, 55), (40, 40, 40), -1)
        cv2.rectangle(frame, (0, 0), (FRAME_W, 3),  (0, 255, 255), -1)
        cv2.putText(frame, "BARCODE MODE",
                    (10, 22), cv2.FONT_HERSHEY_SIMPLEX,
                    0.65, (0, 255, 255), 2, cv2.LINE_AA)
        cv2.putText(frame, "Hold barcode in front | 'f' for fruit mode",
                    (10, 48), cv2.FONT_HERSHEY_SIMPLEX,
                    0.38, (180, 180, 180), 1, cv2.LINE_AA)

    # -----------------------------------------------
    # FRUIT MODE
    # -----------------------------------------------
    elif MODE == "fruit":
        if model and frame_count % PREDICT_EVERY == 0:
            feat       = extract_features_from_frame(frame)
            prediction = model.predict([feat])[0]

            # If background class exists in model use it directly
            if prediction.lower() in NON_FRUIT_CLASSES:
                confirm_buffer.append("No Fruit Detected")
            else:
                # Use probability to filter uncertain predictions
                if hasattr(model, 'predict_proba'):
                    proba     = model.predict_proba([feat])[0]
                    max_proba = float(np.max(proba))
                    if max_proba > 0.55:
                        confirm_buffer.append(prediction)
                    else:
                        confirm_buffer.append("No Fruit Detected")
                else:
                    # Fallback to decision function
                    scores     = model.decision_function([feat])
                    max_score  = float(np.max(scores))
                    if max_score > 1.5:
                        confirm_buffer.append(prediction)
                    else:
                        confirm_buffer.append("No Fruit Detected")

            # Keep buffer at fixed size
            if len(confirm_buffer) > CONFIRM_COUNT:
                confirm_buffer.pop(0)

            # Stable prediction — majority vote from buffer
            if len(confirm_buffer) >= CONFIRM_COUNT:
                most_common = max(set(confirm_buffer), key=confirm_buffer.count)
                vote_count  = confirm_buffer.count(most_common)
                # Need 80% agreement
                if vote_count >= CONFIRM_COUNT * 0.8:
                    current_fruit = most_common
                else:
                    current_fruit = "No Fruit Detected"

        # Draw fruit mode UI
        cv2.rectangle(frame, (0, 0), (FRAME_W, 65), (25, 35, 25), -1)
        cv2.rectangle(frame, (0, 0), (FRAME_W, 3),  (0, 255, 0), -1)
        cv2.putText(frame, "FRUIT MODE",
                    (10, 22), cv2.FONT_HERSHEY_SIMPLEX,
                    0.65, (0, 255, 0), 2, cv2.LINE_AA)

        if current_fruit == "No Fruit Detected":
            fruit_color = (100, 100, 100)
            fruit_text  = "No Fruit Detected"
        else:
            fruit_color = (0, 255, 0)
            fruit_text  = f"Detected: {current_fruit}"

        cv2.putText(frame, fruit_text,
                    (10, 50), cv2.FONT_HERSHEY_SIMPLEX,
                    0.55, fruit_color, 1, cv2.LINE_AA)

        cv2.putText(frame, "'a' add fruit | 'b' barcode mode",
                    (10, FRAME_H - 10), cv2.FONT_HERSHEY_SIMPLEX,
                    0.38, (150, 150, 150), 1, cv2.LINE_AA)

    # -----------------------------------------------
    # STATUS BAR
    # -----------------------------------------------
    if time.time() - last_status_time < STATUS_DISPLAY and last_status:
        cv2.rectangle(frame, (0, FRAME_H - 52), (FRAME_W, FRAME_H - 25), (20, 20, 20), -1)
        cv2.putText(frame, last_status,
                    (8, FRAME_H - 32), cv2.FONT_HERSHEY_SIMPLEX,
                    0.45, (0, 200, 255), 1, cv2.LINE_AA)

    cv2.imshow("Smart Trolley Scanner", frame)

    # -----------------------------------------------
    # KEYS
    # -----------------------------------------------
    key = cv2.waitKey(1) & 0xFF

    if key == 27:
        print("[INFO] Closing...")
        break

    elif key == ord('b'):
        MODE = "barcode"
        current_fruit  = "No Fruit Detected"
        confirm_buffer = []
        show_status("Switched to BARCODE mode")
        print("[INFO] Switched to BARCODE mode")

    elif key == ord('f'):
        if model:
            MODE = "fruit"
            current_fruit  = "No Fruit Detected"
            confirm_buffer = []
            show_status("Switched to FRUIT mode")
            print("[INFO] Switched to FRUIT mode")
        else:
            show_status("Fruit model not found!")

    elif key == ord('a'):
        if MODE != "fruit":
            show_status("Switch to fruit mode first! Press 'f'")
        elif current_fruit == "No Fruit Detected":
            show_status("No fruit detected - hold fruit closer")
        else:
            now = time.time()
            if now - last_fruit_sent > FRUIT_GAP:
                print(f"[FRUIT] Adding: {current_fruit}")
                add_fruit_to_cart(current_fruit)
                last_fruit_sent = now
            else:
                remaining = int(FRUIT_GAP - (now - last_fruit_sent)) + 1
                show_status(f"Wait {remaining}s before adding again")

    # FPS cap
    elapsed = time.time() - t0
    sleep_t = FRAME_DELAY - elapsed
    if sleep_t > 0:
        time.sleep(sleep_t)

cap.release()
cv2.destroyAllWindows()
print("[INFO] Scanner closed")
