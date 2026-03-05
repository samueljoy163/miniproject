from db import add_product, get_all_products, delete_product


def show_menu():
    print("\n" + "=" * 40)
    print("   🛒 Smart Trolley — Product Manager")
    print("=" * 40)
    print("  1. View all products")
    print("  2. Add / Update product")
    print("  3. Delete product")
    print("  4. Exit")
    print("=" * 40)


def view_products():
    products = get_all_products()
    if not products:
        print("⚠️  No products found")
        return
    print(f"\n{'Barcode':<20} {'Name':<30} {'Price':>8}")
    print("-" * 60)
    for p in products:
        print(f"{p['barcode']:<20} {p['name']:<30} ₹{p['price']:>7.2f}")
    print(f"\nTotal: {len(products)} products")


def add_product_menu():
    print("\n── Add / Update Product ──")
    barcode = input("Barcode: ").strip()
    name    = input("Name: ").strip()
    if not barcode or not name:
        print("❌ Barcode and name required")
        return
    try:
        price = float(input("Price (₹): ").strip())
    except ValueError:
        print("❌ Invalid price")
        return
    print(f"✅ Saved: {name} ₹{price}" if add_product(barcode, name, price) else "❌ Failed to save")


def delete_product_menu():
    print("\n── Delete Product ──")
    view_products()
    barcode = input("\nBarcode to delete: ").strip()
    if not barcode:
        print("❌ Barcode required")
        return
    if input(f"Delete {barcode}? (yes/no): ").strip().lower() == "yes":
        print(f"✅ Deleted: {barcode}" if delete_product(barcode) else "❌ Failed to delete")
    else:
        print("❌ Cancelled")


def main():
    while True:
        show_menu()
        choice = input("Choice (1-4): ").strip()
        {"1": view_products, "2": add_product_menu, "3": delete_product_menu}.get(choice, lambda: print("❌ Enter 1-4"))()
        if choice == "4":
            print("👋 Bye!")
            break


if __name__ == "__main__":
    main()