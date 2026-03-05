"""
diagnose.py — Run this to find and fix the connection problem
=============================================================
Run as Administrator: python diagnose.py
"""

import sys
import os
import socket
import subprocess
import platform
import urllib.request

def ok(msg):   print(f"  ✅ {msg}")
def fail(msg): print(f"  ❌ {msg}")
def info(msg): print(f"  ℹ️  {msg}")
def sep():     print("-" * 55)

print("=" * 55)
print("  Smart Trolley — Connection Diagnostics")
print("=" * 55)

# -----------------------------------------------
# 1. GET LAPTOP IP
# -----------------------------------------------
sep()
print("[1] Finding laptop IP address...")

def get_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return None

ip = get_ip()
if ip and not ip.startswith("127."):
    ok(f"Laptop IP: {ip}")
    print(f"\n  👉 TYPE THIS on your phone browser: http://{ip}:5000")
else:
    fail("Could not detect IP. Is WiFi connected?")
    ip = "unknown"

# -----------------------------------------------
# 2. CHECK FLASK IS RUNNING
# -----------------------------------------------
sep()
print("[2] Checking if Flask is running on port 5000...")

try:
    urllib.request.urlopen("http://localhost:5000/cart", timeout=2)
    ok("Flask is running on port 5000")
except Exception as e:
    if "Connection refused" in str(e):
        fail("Flask is NOT running. Start it first: python App.py")
    else:
        ok("Flask is running (got a response)")

# -----------------------------------------------
# 3. CHECK WINDOWS FIREWALL
# -----------------------------------------------
sep()
print("[3] Checking Windows Firewall for port 5000...")

if platform.system() == "Windows":
    try:
        result = subprocess.run(
            ["netsh", "advfirewall", "firewall", "show", "rule",
             "name=SmartTrolley", "verbose"],
            capture_output=True, text=True
        )
        if "SmartTrolley" in result.stdout:
            ok("Firewall rule 'SmartTrolley' already exists")
        else:
            fail("No firewall rule found for port 5000")
            print("\n  🔧 Fixing — adding firewall rule now...")

            import ctypes
            is_admin = ctypes.windll.shell32.IsUserAnAdmin()

            if is_admin:
                subprocess.run([
                    "netsh", "advfirewall", "firewall", "add", "rule",
                    "name=SmartTrolley",
                    "dir=in",
                    "action=allow",
                    "protocol=TCP",
                    "localport=5000"
                ], check=True)
                ok("Firewall rule added! Try connecting from phone now.")
            else:
                fail("Script not running as Administrator")
                print("\n  ⚠️  Run this to fix firewall manually:")
                print()
                print("  Option A — Run diagnose.py as Administrator:")
                print("    Right-click cmd → Run as Administrator")
                print("    python diagnose.py")
                print()
                print("  Option B — Paste this in Admin cmd:")
                print(f"    netsh advfirewall firewall add rule name=SmartTrolley dir=in action=allow protocol=TCP localport=5000")

    except Exception as e:
        fail(f"Could not check firewall: {e}")
else:
    info("Linux detected — checking ufw...")
    try:
        result = subprocess.run(["ufw", "status"], capture_output=True, text=True)
        if "5000" in result.stdout:
            ok("Port 5000 is open in ufw")
        elif "inactive" in result.stdout.lower():
            ok("ufw is inactive (firewall off) — port should be accessible")
        else:
            fail("Port 5000 may be blocked")
            print("    Fix: sudo ufw allow 5000")
    except:
        info("ufw not found — firewall probably not blocking")

# -----------------------------------------------
# 4. CHECK HOSTNAME RESOLUTION
# -----------------------------------------------
sep()
print("[4] Checking if 'smarttrolley.local' resolves...")

try:
    resolved = socket.gethostbyname("smarttrolley.local")
    ok(f"'smarttrolley.local' resolves to: {resolved}")
except:
    fail("'smarttrolley.local' does NOT resolve")
    info("mDNS not working yet — use IP address instead (see step 1)")
    info("After setup.py + reboot, the hostname will work")

# -----------------------------------------------
# 5. SUMMARY
# -----------------------------------------------
sep()
print("\n[SUMMARY] Try these URLs on your phone browser:\n")
if ip and ip != "unknown":
    print(f"  🥇 Best (direct IP):  http://{ip}:5000")
print(f"  🥈 Hostname:          http://smarttrolley.local:5000")
print()
print("Both phone and laptop MUST be on same WiFi ✅")
print()
print("If still not working after firewall fix → restart Flask")
sep()
