from flask import Flask, request, jsonify
import mysql.connector
import requests
import traceback  # ← For debugging

app = Flask(__name__)

# DB config (reusable)
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "Ananas09082004",
    "database": "ecommerce_system",
    "port": 3306
}

@app.route("/api/pricing/calculate", methods=["POST"])
def calculate_price():
    try:
        data = request.get_json()
        if not data or 'products' not in data:
            return jsonify({"error": "Missing 'products' in request"}), 400

        # Create a fresh cursor for this request
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor(dictionary=True)

        final_products = []
        total = 0

        for item in data['products']:
            product_id = item['product_id']
            quantity = item['quantity']

            # Get price from Inventory Service
            response = requests.get(f"http://localhost:5002/api/inventory/check/{product_id}", timeout=5)
            if response.status_code != 200:
                conn.close()
                return jsonify({"error": f"Product {product_id} not found in inventory"}), 404
            product = response.json()
            unit_price = product['unit_price']

            # Check discount rules
            cursor.execute(
                "SELECT discount_percentage FROM pricing_rules WHERE product_id = %s AND min_quantity <= %s",
                (product_id, quantity)
            )
            row = cursor.fetchone()
            discount = float(row['discount_percentage']) if row else 0.0  

            final_price = float(unit_price) * quantity * (1 - discount / 100)
            final_products.append({
                "product_id": product_id,
                "unit_price": float(unit_price),
                "quantity": quantity,
                "discount_percent": discount,
                "final_price": round(final_price, 2)
            })
            total += final_price

        conn.close()
        return jsonify({
            "products": final_products,
            "total": round(total, 2)
        })

    except Exception as e:
        # Print real error to console
        print("PRICING SERVICE ERROR:")
        traceback.print_exc()
        return jsonify({"error": "Internal server error", "details": str(e)}), 500

if __name__ == "__main__":
    app.run(port=5003, debug=True)