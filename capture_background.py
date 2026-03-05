import sys
sys.stdout.reconfigure(encoding='utf-8')

import cv2
import os

SAVE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dataset", "background")
os.makedirs(SAVE_DIR, exist_ok=True)

cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 320)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)

count = len(os.listdir(SAVE_DIR))
print(f"[INFO] Saving to: {SAVE_DIR} | Existing: {count}")
print("[INFO] SPACE=capture | ESC=quit")

while True:
    ret, frame = cap.read()
    if not ret:
        break

    display = frame.copy()
    cv2.putText(display, f"Background: {count} saved", (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
    cv2.putText(display, "SPACE=capture  ESC=quit", (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (180, 180, 180), 1)
    cv2.putText(display, "Point at: desk/hand/wall/face", (10, 75), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (100, 255, 100), 1)
    cv2.imshow("Capture Background", display)

    key = cv2.waitKey(1) & 0xFF
    if key == 27:
        break
    elif key == 32:
        cv2.imwrite(os.path.join(SAVE_DIR, f"bg_{count:04d}.jpg"), frame)
        count += 1
        print(f"[OK] Saved {count}")

cap.release()
cv2.destroyAllWindows()
print(f"[OK] Done! {count} background images saved")