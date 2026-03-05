"""
setup.py — One-time setup for Smart AI Trolley
===============================================
Run this ONCE on your laptop, then never again.

What it does:
  1. Renames your laptop to 'smarttrolley'
  2. Enables mDNS so phones can find it as 'smarttrolley.local'
  3. Prints the permanent QR URL

After running:
  - Restart your laptop
  - Print/paste the QR from static/access_qr.png onto the trolley
  - That QR works FOREVER on any network (home WiFi, hotspot, any LAN)

Usage:
  Windows (run as Administrator): python setup.py
  Linux:                          sudo python3 setup.py
"""

import sys
import os
import platform
import subprocess

HOSTNAME    = "smarttrolley"
MDNS_HOST   = f"{HOSTNAME}.local"
FINAL_URL   = f"http://{MDNS_HOST}:5000"

def separator():
    print("=" * 55)

def step(n, msg):
    print(f"\n[{n}] {msg}")

def ok(msg):
    print(f"    ✅ {msg}")

def warn(msg):
    print(f"    ⚠️  {msg}")

def err(msg):
    print(f"    ❌ {msg}")

# -----------------------------------------------
# WINDOWS SETUP
# -----------------------------------------------
def setup_windows():
    import ctypes
    if not ctypes.windll.shell32.IsUserAnAdmin():
        err("Please run this script as Administrator")
        err("Right-click cmd.exe → Run as Administrator → python setup.py")
        sys.exit(1)

    step(1, "Setting laptop hostname to 'smarttrolley'")
    try:
        # Set via registry (survives restarts)
        subprocess.run([
            "reg", "add",
            r"HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Control\ComputerName\ComputerName",
            "/v", "ComputerName", "/t", "REG_SZ", "/d", HOSTNAME, "/f"
        ], check=True, capture_output=True)
        subprocess.run([
            "reg", "add",
            r"HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Control\ComputerName\ActiveComputerName",
            "/v", "ComputerName", "/t", "REG_SZ", "/d", HOSTNAME, "/f"
        ], check=True, capture_output=True)
        ok(f"Hostname set to '{HOSTNAME}'")
    except Exception as e:
        err(f"Could not set hostname: {e}")

    step(2, "Enabling mDNS (Bonjour / DNS-SD)")
    try:
        # Enable mDNS via Windows Features (built-in on Win10/11)
        subprocess.run([
            "reg", "add",
            r"HKEY_LOCAL_MACHINE\SOFTWARE\Policies\Microsoft\Windows NT\DNSClient",
            "/v", "EnableMulticast", "/t", "REG_DWORD", "/d", "1", "/f"
        ], check=True, capture_output=True)
        ok("mDNS enabled in registry")
    except Exception as e:
        warn(f"Could not set registry: {e}")

    try:
        # Also start/enable the mDNS service (built into Win10 1809+)
        subprocess.run(["sc", "config", "Dnscache", "start=", "auto"],
                       check=True, capture_output=True)
        subprocess.run(["net", "start", "Dnscache"],
                       capture_output=True)  # may already be running
        ok("DNS Client service set to auto-start")
    except Exception as e:
        warn(f"DNS service: {e}")

    step(3, "Generating permanent QR code")
    _generate_qr()

    separator()
    print("\n🎉 Setup complete!\n")
    print(f"   Permanent QR URL : {FINAL_URL}")
    print(f"   QR image saved   : static/access_qr.png")
    print()
    print("⚠️  IMPORTANT — Next steps:")
    print("   1. RESTART your laptop now (hostname change needs reboot)")
    print("   2. Print static/access_qr.png and stick it on the trolley")
    print("   3. Start backend: python App.py")
    print("   4. Phone MUST be on the same WiFi or hotspot as the laptop")
    print()
    print("   That QR will NEVER need to change again ✅")
    separator()

# -----------------------------------------------
# LINUX SETUP
# -----------------------------------------------
def setup_linux():
    if os.geteuid() != 0:
        err("Please run with sudo: sudo python3 setup.py")
        sys.exit(1)

    step(1, "Setting laptop hostname to 'smarttrolley'")
    try:
        with open("/etc/hostname", "w") as f:
            f.write(HOSTNAME + "\n")
        subprocess.run(["hostnamectl", "set-hostname", HOSTNAME],
                       check=True, capture_output=True)
        ok(f"Hostname set to '{HOSTNAME}'")
    except Exception as e:
        err(f"Could not set hostname: {e}")

    # Update /etc/hosts
    try:
        with open("/etc/hosts", "r") as f:
            hosts = f.read()
        if HOSTNAME not in hosts:
            with open("/etc/hosts", "a") as f:
                f.write(f"\n127.0.1.1\t{HOSTNAME}\n")
            ok("/etc/hosts updated")
        else:
            ok("/etc/hosts already has entry")
    except Exception as e:
        warn(f"/etc/hosts: {e}")

    step(2, "Installing and enabling avahi-daemon (mDNS)")
    try:
        subprocess.run(["apt-get", "install", "-y", "avahi-daemon"],
                       check=True, capture_output=True)
        subprocess.run(["systemctl", "enable", "avahi-daemon"],
                       check=True, capture_output=True)
        subprocess.run(["systemctl", "start", "avahi-daemon"],
                       check=True, capture_output=True)
        ok("avahi-daemon installed and running")
    except Exception as e:
        warn(f"avahi-daemon: {e} — install manually: sudo apt install avahi-daemon")

    step(3, "Generating permanent QR code")
    _generate_qr()

    separator()
    print("\n🎉 Setup complete!\n")
    print(f"   Permanent QR URL : {FINAL_URL}")
    print(f"   QR image saved   : static/access_qr.png")
    print()
    print("⚠️  IMPORTANT — Next steps:")
    print("   1. Log out and log back in (or reboot) to apply hostname")
    print("   2. Print static/access_qr.png and stick it on the trolley")
    print("   3. Start backend: python3 App.py")
    print("   4. Phone MUST be on the same WiFi or hotspot as the laptop")
    print()
    print("   That QR will NEVER need to change again ✅")
    separator()

# -----------------------------------------------
# QR GENERATION
# -----------------------------------------------
def _generate_qr():
    try:
        import qrcode
        os.makedirs("static", exist_ok=True)
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=15,
            border=4,
        )
        qr.add_data(FINAL_URL)
        qr.make(fit=True)
        qr.make_image(fill_color="black", back_color="white").save("static/access_qr.png")
        ok(f"QR saved: static/access_qr.png  →  {FINAL_URL}")
    except ImportError:
        warn("qrcode not installed. Run: pip install qrcode[pil]")
    except Exception as e:
        err(f"QR generation failed: {e}")

# -----------------------------------------------
# MAIN
# -----------------------------------------------
if __name__ == "__main__":
    separator()
    print("  Smart AI Trolley — One-Time Setup")
    separator()
    print(f"\n  This will:")
    print(f"    • Rename this laptop to '{HOSTNAME}'")
    print(f"    • Enable mDNS so phones find it as '{MDNS_HOST}'")
    print(f"    • Generate a permanent QR → {FINAL_URL}")
    print()
    confirm = input("  Proceed? (yes/no): ").strip().lower()
    if confirm != "yes":
        print("  Cancelled.")
        sys.exit(0)

    os_name = platform.system()
    if os_name == "Windows":
        setup_windows()
    elif os_name == "Linux":
        setup_linux()
    else:
        err(f"Unsupported OS: {os_name}")
        err("Set hostname manually and install mDNS for your OS")
        _generate_qr()
