import sys
sys.stdout.reconfigure(encoding='utf-8')

import os
import socket
import platform
import requests
import qrcode

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from weight import get_weight
from db import get_product, add_product

BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
REACT_BUILD = os.path.join(BASE_DIR, "frontend", "build")
QR_DIR      = os.path.join(BASE_DIR, "qr_assets")

app = Flask(__name__, static_folder=None)
CORS(app)

FRUIT_PRICE = {"pomegranates": 200, "peaches": 150, "strawberries": 180}
cart = {}


def get_local_ip():
    env_ip = os.environ.get("TROLLEY_IP", "").strip()
    if env_ip:
        return env_ip
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def generate_qr_for_ip(ip, filename):
    url = f"http://{ip}:5000"
    os.makedirs(QR_DIR, exist_ok=True)
    qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_H, box_size=10, border=4)
    qr.add_data(url)
    qr.make(fit=True)
    qr.make_image(fill_color="black", back_color="white").save(os.path.join(QR_DIR, filename))
    print(f"[OK] QR generated -> {url}")


def generate_access_qr():
    ip = get_local_ip()
    generate_qr_for_ip(ip, "access_qr.png")
    # Also generate QR for all IPs passed via env
    all_ips_env = os.environ.get("TROLLEY_ALL_IPS", "")
    if all_ips_env:
        for i, extra_ip in enumerate(all_ips_env.split(",")):
            extra_ip = extra_ip.strip()
            if extra_ip and extra_ip != ip:
                generate_qr_for_ip(extra_ip, f"access_qr_{i}.png")


generate_access_qr()


@app.route("/access_info")
def access_info():
    ip = get_local_ip()
    all_ips_env = os.environ.get("TROLLEY_ALL_IPS", "")
    all_ips = [i.strip() for i in all_ips_env.split(",") if i.strip()] if all_ips_env else [ip]

    labels = {ip: "Current Network"}
    for i_ip in all_ips:
        if i_ip.startswith("192.168.43.") or i_ip.startswith("172.20.10."):
            labels[i_ip] = "Mobile Hotspot"
        elif i_ip.startswith("192.168.1.") or i_ip.startswith("192.168.0."):
            labels[i_ip] = "Home / College WiFi"
        elif i_ip.startswith("10."):
            labels[i_ip] = "College / Org Network"

    qr_list = []
    for i, i_ip in enumerate(all_ips):
        fname = "access_qr.png" if i == 0 else f"access_qr_{i}.png"
        qr_list.append({
            "url": f"http://{i_ip}:5000",
            "qr_image": f"http://{ip}:5000/qr/{fname}",
            "label": labels.get(i_ip, "")
        })

    return jsonify({
        "url": f"http://{ip}:5000",
        "qr_image": f"http://{ip}:5000/qr/access_qr.png",
        "qr_list": qr_list
    })


@app.route("/qr/<path:filename>")
def serve_qr(filename):
    return send_from_directory(QR_DIR, filename)


@app.route("/scan", methods=["POST"])
def scan_item():
    barcode = request.json.get("barcode", "").strip()
    if not barcode:
        return jsonify({"error": "No barcode provided"}), 400
    product = get_product(barcode)
    if not product:
        try:
            r = requests.get(f"https://world.openfoodfacts.org/api/v0/product/{barcode}.json", timeout=3)
            data = r.json()
            if data.get("status") == 1:
                p = data["product"]
                name = p.get("product_name", "Unknown Product")
                brand = p.get("brands", "")
                product = {"name": f"{name} ({brand})" if brand else name, "price": 0}
            else:
                product = {"name": f"Unknown ({barcode})", "price": 0}
        except Exception as e:
            print(f"[WARN] {e}")
            product = {"name": f"Unknown ({barcode})", "price": 0}
    if barcode in cart:
        del cart[barcode]
        action = "removed"
    else:
        cart[barcode] = dict(product)
        action = "added"
    return jsonify({"cart": cart, "action": action})


@app.route("/add_fruit", methods=["POST"])
def add_fruit():
    fruit = request.json.get("fruit", "").lower().strip()
    if fruit not in FRUIT_PRICE:
        return jsonify({"error": f"Unknown fruit: {fruit}"}), 400
    weight_kg = get_weight() / 1000.0
    price = round(FRUIT_PRICE[fruit] * weight_kg, 2)
    cart[fruit] = {"name": fruit.capitalize(), "weight": round(weight_kg, 3), "price": price}
    return jsonify({"cart": cart})


@app.route("/cart")
def get_cart():
    return jsonify({"cart": cart, "total": round(sum(i["price"] for i in cart.values()), 2)})


@app.route("/remove/<item_key>", methods=["DELETE"])
def remove_item(item_key):
    if cart.pop(item_key, None) is None:
        return jsonify({"error": "Item not in cart"}), 404
    return jsonify({"cart": cart})


@app.route("/clear", methods=["POST"])
def clear_cart():
    cart.clear()
    return jsonify({"message": "Cart cleared", "cart": {}})


@app.route("/update_price", methods=["POST"])
def update_price():
    key = request.json.get("key", "").strip()
    price = request.json.get("price")
    if not key or key not in cart:
        return jsonify({"error": "Item not in cart"}), 404
    if price is None or float(price) < 0:
        return jsonify({"error": "Invalid price"}), 400
    cart[key]["price"] = round(float(price), 2)
    return jsonify({"cart": cart})


@app.route("/save_product", methods=["POST"])
def save_product():
    barcode = request.json.get("barcode", "").strip()
    name = request.json.get("name", "").strip()
    price = request.json.get("price", 0)
    if not barcode or not name:
        return jsonify({"error": "Barcode and name required"}), 400
    if add_product(barcode, name, float(price)):
        return jsonify({"message": "Product saved"})
    return jsonify({"error": "Could not save product"}), 500


@app.route("/checkout", methods=["POST"])
def checkout():
    total = round(sum(i["price"] for i in cart.values()), 2)
    upi_link = f"upi://pay?pa=yourupi@okaxis&pn=SmartTrolley&am={total}&cu=INR"
    os.makedirs(QR_DIR, exist_ok=True)
    qrcode.make(upi_link).save(os.path.join(QR_DIR, "payment_qr.png"))
    cart.clear()
    ip = get_local_ip()
    return jsonify({
        "message": "Checkout successful",
        "total": total,
        "upi_link": upi_link,
        "qr_image": f"http://{ip}:5000/qr/payment_qr.png",
    })


@app.route("/", defaults={"path": ""})
@app.route("/<path:path>")
def serve_react(path):
    if not os.path.exists(REACT_BUILD):
        return "Frontend not built. Run: cd frontend && npm run build", 503
    full_path = os.path.join(REACT_BUILD, path)
    if path and os.path.exists(full_path):
        return send_from_directory(REACT_BUILD, path)
    return send_from_directory(REACT_BUILD, "index.html")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)