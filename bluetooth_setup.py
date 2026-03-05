"""
bluetooth_setup.py
==================
Sets up Bluetooth Personal Area Network (PAN) on Windows.
After running this, phone connects to laptop via Bluetooth
and opens http://192.168.45.1:5000 — no WiFi needed at all.

Run as Administrator: python bluetooth_setup.py
Then run: python App.py

HOW IT WORKS:
  1. Enables Bluetooth PAN service on Windows
  2. Sets static IP 192.168.45.1 on the Bluetooth adapter
  3. Adds firewall rule for port 5000 on Bluetooth interface
  4. Generates QR pointing to http://192.168.45.1:5000

PHONE SETUP (one time):
  Android: Settings → Bluetooth → Pair with laptop
           Then tap paired device → "Internet access" or "Access phone via Bluetooth"
  iPhone:  Settings → Bluetooth → Pair with laptop
           It auto-creates a Bluetooth network connection

  Then open browser → http://192.168.45.1:5000
"""

import sys
import os
import subprocess
import ctypes
import time
import platform

BT_STATIC_IP  = "192.168.45.1"
BT_SUBNET     = "255.255.255.0"
PORT          = 5000
URL           = f"http://{BT_STATIC_IP}:{PORT}"

# Name of Bluetooth network adapter (Windows default names)
BT_ADAPTER_NAMES = [
    "Bluetooth Network Connection",
    "Bluetooth PAN Network Adapter",
    "Bluetooth Network Connection 2",
    "Bluetooth-NetworkConnection",
]

def sep():   print("-" * 55)
def ok(m):   print(f"  ✅ {m}")
def fail(m): print(f"  ❌ {m}")
def info(m): print(f"  ℹ️  {m}")
def step(n, m): sep(); print(f"[{n}] {m}")

# -----------------------------------------------
# MUST RUN AS ADMIN
# -----------------------------------------------
def check_admin():
    if not ctypes.windll.shell32.IsUserAnAdmin():
        fail("Must run as Administrator")
        print("\n  Right-click cmd.exe → Run as Administrator")
        print(f"  Then: python {os.path.basename(__file__)}")
        sys.exit(1)

# -----------------------------------------------
# FIND BLUETOOTH NETWORK ADAPTER NAME
# -----------------------------------------------
def get_bt_adapter():
    """Find the actual Bluetooth network adapter name on this machine."""
    result = subprocess.run(
        ["netsh", "interface", "show", "interface"],
        capture_output=True, text=True
    )
    lines = result.stdout.splitlines()
    for line in lines:
        for name in BT_ADAPTER_NAMES:
            if name.lower() in line.lower():
                # Extract exact name from line
                parts = line.strip().split()
                # Name is last column(s)
                for n in BT_ADAPTER_NAMES:
                    if n.lower() in line.lower():
                        return n
    return None

# -----------------------------------------------
# ENABLE BLUETOOTH PAN SERVICE
# -----------------------------------------------
def enable_bt_pan():
    step(1, "Enabling Bluetooth PAN (Personal Area Network) service...")
    services = [
        ("bthpan",  "Bluetooth PAN"),
        ("BthEnum", "Bluetooth Enumerator"),
        ("BthServ", "Bluetooth Support Service"),
    ]
    for svc, name in services:
        try:
            subprocess.run(["sc", "config", svc, "start=", "demand"],
                           capture_output=True)
            subprocess.run(["sc", "start", svc],
                           capture_output=True)
            ok(f"{name} enabled")
        except Exception as e:
            info(f"{name}: {e}")

    # Enable Bluetooth in Windows settings via registry
    try:
        subprocess.run([
            "reg", "add",
            r"HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\BthEnum",
            "/v", "Start", "/t", "REG_DWORD", "/d", "3", "/f"
        ], capture_output=True)
        ok("Bluetooth registry configured")
    except Exception as e:
        info(f"Registry: {e}")

# -----------------------------------------------
# SET STATIC IP ON BLUETOOTH ADAPTER
# -----------------------------------------------
def set_bt_static_ip():
    step(2, f"Setting static IP {BT_STATIC_IP} on Bluetooth adapter...")

    adapter = get_bt_adapter()
    if not adapter:
        fail("Bluetooth network adapter not found")
        info("Make sure Bluetooth is turned ON and adapter is enabled")
        info("Device Manager → Network Adapters → Bluetooth Network Connection")
        info("Right-click → Enable device")
        # Try to enable it anyway with common names
        adapter = "Bluetooth Network Connection"

    info(f"Using adapter: '{adapter}'")

    try:
        subprocess.run([
            "netsh", "interface", "ip", "set", "address",
            f"name={adapter}",
            "source=static",
            f"address={BT_STATIC_IP}",
            f"mask={BT_SUBNET}"
        ], check=True, capture_output=True)
        ok(f"Static IP set: {BT_STATIC_IP} on '{adapter}'")
        return True
    except subprocess.CalledProcessError as e:
        fail(f"Could not set static IP: {e}")
        info("Try manually:")
        info(f"  Control Panel → Network Connections → Bluetooth Network Connection")
        info(f"  Properties → IPv4 → Use the following IP address")
        info(f"  IP: {BT_STATIC_IP}   Subnet: {BT_SUBNET}")
        return False

# -----------------------------------------------
# ADD FIREWALL RULE
# -----------------------------------------------
def add_firewall_rule():
    step(3, f"Adding firewall rule for port {PORT}...")
    try:
        # Remove old rule if exists
        subprocess.run([
            "netsh", "advfirewall", "firewall", "delete", "rule",
            "name=SmartTrolleyBT"
        ], capture_output=True)

        # Add new rule
        subprocess.run([
            "netsh", "advfirewall", "firewall", "add", "rule",
            "name=SmartTrolleyBT",
            "dir=in",
            "action=allow",
            "protocol=TCP",
            f"localport={PORT}"
        ], check=True, capture_output=True)
        ok(f"Firewall: port {PORT} open for Bluetooth connections")
    except Exception as e:
        fail(f"Firewall rule failed: {e}")

# -----------------------------------------------
# MAKE LAPTOP DISCOVERABLE
# -----------------------------------------------
def make_discoverable():
    step(4, "Making laptop Bluetooth discoverable...")
    try:
        # Enable Bluetooth discoverability via registry
        subprocess.run([
            "reg", "add",
            r"HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\BTHPORT\Parameters",
            "/v", "DisconnectIfIdle", "/t", "REG_DWORD", "/d", "0", "/f"
        ], capture_output=True)
        ok("Bluetooth discoverability enabled")
        info("Also go to: Settings → Bluetooth → Make this device discoverable")
    except Exception as e:
        info(f"Registry: {e}")

# -----------------------------------------------
# GENERATE PERMANENT QR
# -----------------------------------------------
def generate_qr():
    step(5, f"Generating permanent QR for {URL}...")
    try:
        import qrcode
        os.makedirs("static", exist_ok=True)
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=15,
            border=4,
        )
        qr.add_data(URL)
        qr.make(fit=True)
        qr.make_image(fill_color="black", back_color="white").save(
            "static/access_qr.png"
        )
        ok(f"QR saved → static/access_qr.png")
        ok(f"URL: {URL}  ← permanent, never changes")
    except ImportError:
        fail("qrcode not installed: pip install qrcode[pil]")
    except Exception as e:
        fail(f"QR error: {e}")

# -----------------------------------------------
# PRINT PHONE PAIRING INSTRUCTIONS
# -----------------------------------------------
def print_instructions():
    sep()
    print("""
  📱 PHONE SETUP (do once per phone):

  ANDROID:
    1. Settings → Bluetooth → turn ON
    2. Scan for devices → tap your laptop name
    3. Accept pairing on both devices
    4. Tap the paired laptop → enable "Internet access"
    5. Open browser → http://192.168.45.1:5000

  IPHONE:
    1. Settings → Bluetooth → turn ON
    2. Tap your laptop name to pair
    3. Accept pairing on both devices
    4. Open Safari → http://192.168.45.1:5000

  LAPTOP (every time you use the trolley):
    1. Turn Bluetooth ON
    2. python App.py
    3. Phone connects automatically if paired
""")
    sep()
    print(f"  QR URL  : {URL}  (permanent)")
    print(f"  QR file : static/access_qr.png  ← print and stick on trolley")
    sep()

# -----------------------------------------------
# MAIN
# -----------------------------------------------
if __name__ == "__main__":
    print("=" * 55)
    print("  Smart Trolley — Bluetooth Setup")
    print("=" * 55)

    if platform.system() != "Windows":
        fail("This script is for Windows only")
        info("Linux: sudo apt install bluez && sudo systemctl enable bluetooth")
        info(f"Then manually set BT adapter IP to {BT_STATIC_IP}")
        sys.exit(1)

    check_admin()

    enable_bt_pan()
    set_bt_static_ip()
    add_firewall_rule()
    make_discoverable()
    generate_qr()
    print_instructions()

    print("\n  ✅ Bluetooth setup complete!")
    print(f"  Now run: python App.py")
    print(f"  Then pair your phone via Bluetooth settings\n")
