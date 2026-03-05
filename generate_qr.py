import sys
sys.stdout.reconfigure(encoding='utf-8')

import qrcode
import socket
import os

STATIC_IP = None
PORT = 3000

os.makedirs("static", exist_ok=True)

try:
    ip = STATIC_IP or socket.gethostbyname(socket.gethostname())
except Exception:
    ip = "localhost"

url = f"http://{ip}:{PORT}"
print(f"[INFO] Generating QR for: {url}")

qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_H, box_size=15, border=4)
qr.add_data(url)
qr.make(fit=True)
qr.make_image(fill_color="black", back_color="white").save("static/trolley_qr_print.png")

print("[OK] Saved -> static/trolley_qr_print.png")
print(f"[OK] URL: {url}")
print("\n[INSTRUCTIONS]")
print("  1. Open: static/trolley_qr_print.png")
print("  2. Print at full size (min 5cm x 5cm)")
print("  3. Laminate and stick on trolley")
print(f"  4. Laptop must always use IP: {ip}")
print("  5. Phone and laptop must be on same WiFi")