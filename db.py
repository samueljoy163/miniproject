import csv
import os

CSV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "products.csv")


def _load_products() -> dict:
    if not os.path.exists(CSV_PATH):
        print(f"⚠️  products.csv not found at {CSV_PATH}")
        return {}
    try:
        with open(CSV_PATH, newline="", encoding="utf-8") as f:
            return {
                row["barcode"].strip(): {
                    "name": row["name"].strip(),
                    "price": float(row.get("price", 0) or 0)
                }
                for row in csv.DictReader(f)
                if row.get("barcode", "").strip() and row.get("name", "").strip()
            }
    except Exception as e:
        print(f"❌ Error reading products.csv: {e}")
        return {}


def _save_products(products: dict):
    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["barcode", "name", "price"])
        writer.writeheader()
        writer.writerows({"barcode": b, "name": p["name"], "price": p["price"]} for b, p in products.items())
    print(f"💾 products.csv saved ({len(products)} products)")


def get_product(barcode: str):
    return _load_products().get(barcode.strip())


def get_all_products() -> list:
    return [{"barcode": b, **p} for b, p in _load_products().items()]


def add_product(barcode: str, name: str, price: float) -> bool:
    try:
        products = _load_products()
        products[barcode.strip()] = {"name": name.strip(), "price": float(price)}
        _save_products(products)
        return True
    except Exception as e:
        print(f"❌ Error saving product: {e}")
        return False


def delete_product(barcode: str) -> bool:
    try:
        products = _load_products()
        if barcode.strip() not in products:
            print(f"⚠️  Barcode {barcode} not found")
            return False
        del products[barcode.strip()]
        _save_products(products)
        return True
    except Exception as e:
        print(f"❌ Error deleting product: {e}")
        return False