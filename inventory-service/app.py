from flask import Flask, jsonify, request
import mysql.connector

app = Flask(__name__)

# ----------------------------
# Connect to MySQL
# ----------------------------
conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Ananas09082004",
    database="ecommerce_system",
    port=3306
)

cursor = conn.cursor()

# ----------------------------
# List all products in inventory
# ----------------------------
@app.route("/api/inventory/list", methods=["GET"])
def list_inventory():
    try:
        cursor.execute(
            "SELECT product_id, product_name, quantity_available, unit_price "
            "FROM inventory"
        )
        rows = cursor.fetchall()

        products = []
        for row in rows:
            products.append({
                "product_id": row[0],
                "product_name": row[1],
                "quantity_available": row[2],
                "unit_price": float(row[3])
            })

        return jsonify(products)
    except Exception as e:
        return jsonify({"error": "Failed to fetch inventory", "details": str(e)}), 500

# ----------------------------
# Check stock availability
# ----------------------------
@app.route("/api/inventory/check/<int:product_id>", methods=["GET"])
def check_stock(product_id):
    cursor.execute(
        "SELECT product_id, product_name, quantity_available, unit_price "
        "FROM Inventory WHERE product_id = %s",
        (product_id,)
    )
    row = cursor.fetchone()

    if row:
        return jsonify({
            "product_id": row[0],
            "product_name": row[1],
            "quantity_available": row[2],
            "unit_price": float(row[3])
        })

    return jsonify({"error": "Product not found"}), 404


# ----------------------------
# Update inventory after an order
# ----------------------------
@app.route("/api/inventory/update", methods=["PUT"])
def update_stock():
    data = request.get_json()
    product_id = data.get("product_id")
    quantity_sold = data.get("quantity_sold")

    if product_id is None or quantity_sold is None:
        return jsonify({"error": "Missing product_id or quantity_sold"}), 400

    # Get current stock
    cursor.execute(
        "SELECT quantity_available FROM Inventory WHERE product_id = %s",
        (product_id,)
    )
    row = cursor.fetchone()

    if row is None:
        return jsonify({"error": "Product not found"}), 404

    new_quantity = row[0] - quantity_sold
    if new_quantity < 0:
        return jsonify({"error": "Not enough stock"}), 400

    # Update inventory
    cursor.execute(
        "UPDATE Inventory SET quantity_available = %s WHERE product_id = %s",
        (new_quantity, product_id)
    )
    conn.commit()

    return jsonify({
        "message": "Inventory updated successfully",
        "product_id": product_id,
        "new_quantity": new_quantity
    })


# ----------------------------
# Run Flask app
# ----------------------------
if __name__ == "__main__":
    app.run(port=5002, debug=True)
