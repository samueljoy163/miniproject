import sys
sys.stdout.reconfigure(encoding='utf-8')

import subprocess
import os
import socket
import time
import platform
import threading

BASE_DIR     = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
IS_WINDOWS   = platform.system() == "Windows"
PYTHON       = sys.executable
FLASK_PORT   = 5000

_processes = []
_lock      = threading.Lock()


def log(label, msg):
    print(f"[{label}] {msg}", flush=True)


def _run(cmd, **kwargs):
    return subprocess.run(cmd, capture_output=True, text=True, **kwargs)


def get_all_ips():
    ips = []
    try:
        result = _run(["ipconfig"])
        adapter = ""
        for line in result.stdout.splitlines():
            if "adapter" in line.lower():
                adapter = line.strip().rstrip(":")
            if "IPv4 Address" in line and ":" in line:
                ip = line.split(":")[-1].strip().replace("(Preferred)", "").strip()
                if ip and not ip.startswith("127."):
                    ips.append((adapter, ip))
    except Exception:
        pass
    return ips


def detect_best_ip(all_ips):
    # Priority: hotspot IP first, then any other
    for adapter, ip in all_ips:
        if ip.startswith("192.168.43.") or ip.startswith("172.20.10.") or ip.startswith("192.168.137."):
            return ip
    for adapter, ip in all_ips:
        return ip
    return "127.0.0.1"


def open_firewall():
    if not IS_WINDOWS:
        return
    _run(["netsh", "advfirewall", "firewall", "delete", "rule", "name=SmartTrolley"])
    r = _run([
        "netsh", "advfirewall", "firewall", "add", "rule",
        "name=SmartTrolley", "dir=in", "action=allow",
        "protocol=TCP", f"localport={FLASK_PORT}"
    ])
    log("FW", "Port 5000 opened" if r.returncode == 0 else "Firewall failed — run as Admin")


def kill_port(port):
    if IS_WINDOWS:
        try:
            result = subprocess.run(
                f"netstat -ano | findstr :{port}",
                shell=True, capture_output=True, text=True
            )
            for line in result.stdout.strip().splitlines():
                parts = line.strip().split()
                if len(parts) >= 5 and f":{port}" in parts[1] and parts[3] == "LISTENING":
                    _run(["taskkill", "/PID", parts[4], "/F"])
                    log("INFO", f"Killed PID {parts[4]} on port {port}")
        except Exception:
            pass
    else:
        try:
            result = _run(["lsof", "-ti", f":{port}"])
            for pid in result.stdout.strip().split():
                _run(["kill", "-9", pid])
        except Exception:
            pass


def npm(args, cwd):
    return subprocess.run(f"npm {args}", cwd=cwd, shell=True, text=True)


def build_frontend():
    if os.path.exists(os.path.join(FRONTEND_DIR, "build", "index.html")):
        log("CHECK", "OK     : frontend/build")
        return True
    log("BUILD", "Building frontend...")
    if not os.path.exists(os.path.join(FRONTEND_DIR, "package.json")):
        log("BUILD", "ERROR: package.json missing")
        return False
    if not os.path.exists(os.path.join(FRONTEND_DIR, "node_modules")):
        log("BUILD", "Running npm install...")
        if npm("install", FRONTEND_DIR).returncode != 0:
            log("BUILD", "npm install failed")
            return False
    log("BUILD", "Running npm run build...")
    if npm("run build", FRONTEND_DIR).returncode != 0:
        log("BUILD", "npm run build failed")
        return False
    log("BUILD", "Frontend built successfully")
    return True


def check_file(name, required=True):
    exists = os.path.exists(os.path.join(BASE_DIR, name))
    log("CHECK", f"{'OK     ' if exists else ('MISSING' if required else 'WARN   ')}: {name}")
    return exists


def preflight():
    log("INFO", "Pre-flight checks...")
    results = [
        check_file("App.py"),
        check_file("db.py"),
        check_file("products.csv"),
        check_file("weight.py"),
        check_file("utils.py"),
        check_file("scanner.py"),
    ]
    check_file("fruit_model.pkl", required=False)
    build_frontend()
    return all(results)


def start_process(label, cmd, cwd=None, extra_env=None):
    log(label, f"Starting: {' '.join(str(c) for c in cmd)}")
    try:
        env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
        if extra_env:
            env.update(extra_env)
        proc = subprocess.Popen(
            cmd,
            cwd=cwd or BASE_DIR,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env=env,
        )
        with _lock:
            _processes.append((label, proc))
        log(label, f"Started (PID {proc.pid})")
        threading.Thread(target=_stream, args=(label, proc), daemon=True).start()
        return proc
    except FileNotFoundError as e:
        log(label, f"FAILED: {e}")
        return None


def _stream(label, proc):
    try:
        for line in proc.stdout:
            line = line.rstrip()
            if line:
                print(f"  [{label}] {line}", flush=True)
    except Exception:
        pass


def stop_all():
    print("\n[INFO] Shutting down...", flush=True)
    with _lock:
        procs = list(_processes)
    for label, proc in procs:
        if proc and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.kill()
            log(label, "Stopped")
    print("[INFO] All stopped. Goodbye!", flush=True)


def monitor():
    while True:
        time.sleep(3)
        with _lock:
            procs = list(_processes)
        for label, proc in procs:
            if proc and proc.poll() is not None:
                log(label, f"{'Exited cleanly' if proc.returncode == 0 else f'CRASHED (exit {proc.returncode})'}")
                with _lock:
                    if (label, proc) in _processes:
                        _processes.remove((label, proc))


def main():
    print("""
==================================================
   Smart AI Trolley Launcher
   Press Ctrl+C to stop all
==================================================
""", flush=True)

    if not preflight():
        print("\n[ERR] Fix issues above then run again.")
        sys.exit(1)

    print("\n[OK] Checks passed\n")

    open_firewall()

    # Detect all IPs BEFORE starting Flask
    all_ips = get_all_ips()

    print("\n  Detected network adapters:", flush=True)
    for i, (adapter, ip) in enumerate(all_ips):
        tag = ""
        if ip.startswith("192.168.43.") or ip.startswith("172.20.10.") or ip.startswith("192.168.137."):
            tag = "  <-- HOTSPOT"
        elif ip.startswith("192.168.1.") or ip.startswith("192.168.0."):
            tag = "  <-- HOME/COLLEGE WIFI"
        print(f"    [{i+1}] {ip}   ({adapter}){tag}", flush=True)

    # Ask user to pick IP if multiple found
    chosen_ip = None
    if len(all_ips) > 1:
        print(f"\n  Multiple networks found!", flush=True)
        print(f"  Enter number to select IP (or press Enter for auto): ", end="", flush=True)
        try:
            choice = input().strip()
            if choice.isdigit() and 1 <= int(choice) <= len(all_ips):
                chosen_ip = all_ips[int(choice) - 1][1]
        except Exception:
            pass

    if not chosen_ip:
        chosen_ip = detect_best_ip(all_ips)

    log("INFO", f"Using IP: {chosen_ip}")

    kill_port(FLASK_PORT)
    time.sleep(1)

    all_ips_str = ",".join(ip for _, ip in all_ips)

    log("INFO", "Starting Flask...")
    flask_proc = start_process(
        "FLASK",
        [PYTHON, "App.py"],
        BASE_DIR,
        extra_env={"TROLLEY_IP": chosen_ip, "TROLLEY_ALL_IPS": all_ips_str}
    )
    if not flask_proc:
        print("[ERR] Flask failed to start.")
        sys.exit(1)

    time.sleep(3)

    log("INFO", "Starting scanner...")
    start_process("SCANNER", [PYTHON, "scanner.py"], BASE_DIR)

    print(f"""
==================================================
   Smart AI Trolley is RUNNING
==================================================

  Laptop  ->  http://localhost:{FLASK_PORT}
  Phone   ->  http://{chosen_ip}:{FLASK_PORT}

  Scanner: b=Barcode  f=Fruit  a=Add  ESC=Quit
  Press Ctrl+C to stop
==================================================
""", flush=True)

    threading.Thread(target=monitor, daemon=True).start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        stop_all()


if __name__ == "__main__":
    main()