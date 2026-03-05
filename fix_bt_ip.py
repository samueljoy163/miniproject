"""
fix_bt_ip.py — Finds your Bluetooth adapter name and sets static IP
Run as Administrator: python fix_bt_ip.py
"""
import subprocess
import sys
import ctypes

BT_IP     = "192.168.45.1"
BT_SUBNET = "255.255.255.0"

if not ctypes.windll.shell32.IsUserAnAdmin():
    print("❌ Run as Administrator")
    sys.exit(1)

# Get all network adapters
print("🔍 Scanning all network adapters...\n")
result = subprocess.run(
    ["netsh", "interface", "show", "interface"],
    capture_output=True, text=True
)
print(result.stdout)

# Also check via wmic for more detail
result2 = subprocess.run(
    ["wmic", "nic", "where", "NetConnectionStatus=2", "get", "NetConnectionID"],
    capture_output=True, text=True
)
print("Connected adapters:")
print(result2.stdout)

# Find Bluetooth ones
lines = result.stdout.splitlines() + result2.stdout.splitlines()
bt_adapters = []
for line in lines:
    l = line.lower()
    if "bluetooth" in l or "bt" in l:
        # Extract adapter name — last part of the line
        parts = line.strip().split()
        if parts:
            # netsh output: Admin State  State  Type  Interface Name
            # Name is everything after the 4th column
            if len(parts) >= 4:
                name = " ".join(parts[3:])
            else:
                name = line.strip()
            if name and name not in bt_adapters:
                bt_adapters.append(name)

print(f"\nFound Bluetooth adapters: {bt_adapters}")
print()

if not bt_adapters:
    print("❌ No Bluetooth adapter found in list above.")
    print("   Look at the list printed above and find the Bluetooth one.")
    name = input("   Type the exact adapter name: ").strip()
    if name:
        bt_adapters = [name]
    else:
        sys.exit(1)

# Try each one
success = False
for adapter in bt_adapters:
    print(f"Trying adapter: '{adapter}'")
    r = subprocess.run([
        "netsh", "interface", "ip", "set", "address",
        f"name={adapter}",
        "source=static",
        f"address={BT_IP}",
        f"mask={BT_SUBNET}"
    ], capture_output=True, text=True)

    if r.returncode == 0:
        print(f"✅ Static IP {BT_IP} set on '{adapter}'")
        success = True
        # Save the working name for start.bat
        with open("bt_adapter_name.txt", "w") as f:
            f.write(adapter)
        print(f"✅ Adapter name saved to bt_adapter_name.txt")
        break
    else:
        print(f"❌ Failed: {r.stderr.strip() or r.stdout.strip()}")

if not success:
    print("\n❌ Could not set IP automatically.")
    print("\n   Do it manually:")
    print("   1. Press Win+R → ncpa.cpl → Enter")
    print("   2. Find your Bluetooth adapter → Right-click → Properties")
    print("   3. Double-click 'Internet Protocol Version 4 (TCP/IPv4)'")
    print("   4. Select 'Use the following IP address'")
    print(f"   5. IP: {BT_IP}    Subnet: {BT_SUBNET}")
    print("   6. Click OK → Close")
    print("\n   Then run: python App.py")
else:
    print(f"\n✅ Done! Now run: python App.py")
    print(f"   Then pair your phone via Bluetooth")
    print(f"   Phone URL: http://{BT_IP}:5000")
