def inventory_collector():
    # Configuration: Categories mapped to their Goods Type (Dry/Wet)
    CATEGORY_CONFIG = {
        "1": {"name": "Produce", "type": "Wet"},
        "2": {"name": "Dairy", "type": "Wet"},
        "3": {"name": "Meat & Seafood", "type": "Wet"},
        "4": {"name": "Frozen Foods", "type": "Wet"},
        "5": {"name": "Beverages", "type": "Wet"},
        "6": {"name": "Canned Goods", "type": "Dry"},
        "7": {"name": "Grains & Pasta", "type": "Dry"},
        "8": {"name": "Bakery", "type": "Dry"},
        "9": {"name": "Snacks", "type": "Dry"},
        "10": {"name": "Household", "type": "Dry"},
    }

    inventory = []

    print("=== Advanced Inventory Collection System ===")
    print("Track items with Quantity, Price, Category, and Goods Type.")
    print("Type 'X' at the item name prompt to finish.\n")

    while True:
        # 1. Get Item Name
        item_name = input("Enter item name: ").strip()
        if item_name.upper() == 'X':
            break
        if not item_name:
            print("⚠ Item name cannot be empty.\n")
            continue

        # 2. Get Quantity
        while True:
            try:
                quantity = int(input(f"Enter quantity for '{item_name}': "))
                if quantity < 0:
                    print("⚠ Quantity cannot be negative.")
                    continue
                break
            except ValueError:
                print("⚠ Please enter a valid whole number.")

        # 3. Select Category from Menu
        print("\n--- Select Category ---")
        for key, value in CATEGORY_CONFIG.items():
            print(f"[{key}] {value['name']} ({value['type']})")

        while True:
            cat_choice = input("Enter category number: ").strip()
            if cat_choice in CATEGORY_CONFIG:
                selected_category = CATEGORY_CONFIG[cat_choice]['name']
                goods_type = CATEGORY_CONFIG[cat_choice]['type']
                break
            else:
                print("⚠ Invalid selection. Please choose a number from the list.")

        # 4. Get Price
        while True:
            try:
                price = float(input(f"Enter price per unit for '{item_name}': $"))
                if price < 0:
                    print("⚠ Price cannot be negative.")
                    continue
                break
            except ValueError:
                print("⚠ Please enter a valid number (e.g., 10.50)")

        # Calculate Totals
        total_value = quantity * price

        # Store Data
        inventory.append({
            'name': item_name,
            'quantity': quantity,
            'category': selected_category,
            'goods_type': goods_type,
            'price': price,
            'total_value': total_value
        })
        print(f"✓ Added: {quantity} x {item_name} | {goods_type} | ${total_value:.2f}\n")

    # --- REPORT GENERATION ---
    print("\n" + "=" * 85)
    print("=== FINAL INVENTORY REPORT ===")
    print("=" * 85)

    if inventory:
        # Table Header
        print(f"{'Item':<20} {'Qty':<6} {'Price':<10} {'Total':<12} {'Category':<15} {'Type':<6}")
        print("-" * 85)

        for item in inventory:
            print(
                f"{item['name']:<20} {item['quantity']:<6} ${item['price']:<9.2f} ${item['total_value']:<11.2f} {item['category']:<15} {item['goods_type']:<6}")

        # --- SUMMARY STATISTICS ---
        print("\n" + "=" * 85)
        print("=== SUMMARY STATISTICS ===")
        print("=" * 85)

        total_items = len(inventory)
        total_qty = sum(item['quantity'] for item in inventory)
        total_value = sum(item['total_value'] for item in inventory)

        print(f"Total Unique Items: {total_items}")
        print(f"Total Quantity:     {total_qty}")
        print(f"Total Inventory Value: ${total_value:.2f}")

        # Dry vs Wet Breakdown
        dry_value = sum(item['total_value'] for item in inventory if item['goods_type'] == 'Dry')
        wet_value = sum(item['total_value'] for item in inventory if item['goods_type'] == 'Wet')
        dry_qty = sum(item['quantity'] for item in inventory if item['goods_type'] == 'Dry')
        wet_qty = sum(item['quantity'] for item in inventory if item['goods_type'] == 'Wet')

        print("\n📦 Goods Type Breakdown:")
        print(f"  {'Dry Goods':<15} | Count: {dry_qty:<6} | Value: ${dry_value:.2f}")
        print(f"  {'Wet Goods':<15} | Count: {wet_qty:<6} | Value: ${wet_value:.2f}")

        # Category Breakdown
        print("\n📊 Value by Category:")
        cat_stats = {}
        for item in inventory:
            cat = item['category']
            if cat not in cat_stats:
                cat_stats[cat] = 0
            cat_stats[cat] += item['total_value']

        # Sort categories by value (highest first)
        for cat, val in sorted(cat_stats.items(), key=lambda x: x[1], reverse=True):
            print(f"  {cat:<20} ${val:.2f}")

    else:
        print("No items were added to the inventory.")

    print("=" * 85)
    print("System Ended.")


if __name__ == "__main__":
    inventory_collector()