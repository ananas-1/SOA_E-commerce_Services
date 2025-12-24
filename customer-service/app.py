from flask import Flask, request, jsonify
import mysql.connector
import requests

app = Flask(__name__)

# ----------------------------
# MySQL Connection
# ----------------------------
try:
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="Ananas09082004",
        database="ecommerce_system",
        port=3306
    )
    cursor = conn.cursor(dictionary=True)  # Enables dict-style access
except mysql.connector.Error as e:
    print(f"Database connection failed: {e}")
    exit(1)

# ----------------------------
# get customer profile
# GET /api/customers/<customer_id>
# ----------------------------
@app.route("/api/customers/<int:customer_id>", methods=["GET"])
def get_customer_profile(customer_id):
    try:
        cursor.execute(
            "SELECT customer_id, name, email, phone, loyalty_points, created_at "
            "FROM customers WHERE customer_id = %s",
            (customer_id,)
        )
        customer = cursor.fetchone()

        if not customer:
            return jsonify({"error": "Customer not found"}), 404

        # Convert datetime to string for JSON compatibility
        customer["created_at"] = customer["created_at"].isoformat()
        return jsonify(customer)

    except Exception as e:
        return jsonify({"error": "Failed to fetch customer", "details": str(e)}), 500

# ----------------------------
# get customer orders
# GET /api/customers/<customer_id>/orders
# ----------------------------
@app.route("/api/customers/<int:customer_id>/orders", methods=["GET"])
def get_customer_orders(customer_id):
    # First, verify customer exists
    cursor.execute("SELECT customer_id FROM customers WHERE customer_id = %s", (customer_id,))
    if not cursor.fetchone():
        return jsonify({"error": "Customer not found"}), 404

    try:
        # Call Order Service
        order_service_url = f"http://localhost:5001/api/orders?customer_id={customer_id}"
        response = requests.get(order_service_url, timeout=5)

        if response.status_code == 200:
            return jsonify(response.json())
        elif response.status_code == 404:
            return jsonify([])  # No orders
        else:
            return jsonify({"error": "Failed to fetch orders from Order Service"}), 500

    except requests.exceptions.RequestException as e:
        return jsonify({"error": "Order Service unreachable", "details": str(e)}), 500

# ----------------------------
# update loyalty points
# PUT /api/customers/<customer_id>/loyalty
# ----------------------------
@app.route("/api/customers/<int:customer_id>/loyalty", methods=["PUT"])
def update_loyalty_points(customer_id):
    # Verify customer exists
    cursor.execute("SELECT loyalty_points FROM customers WHERE customer_id = %s", (customer_id,))
    row = cursor.fetchone()
    if not row:
        return jsonify({"error": "Customer not found"}), 404

    data = request.get_json()
    points_to_add = data.get("loyalty_points_to_add")

    if points_to_add is None or not isinstance(points_to_add, int):
        return jsonify({"error": "Missing or invalid 'loyalty_points_to_add'"}), 400

    new_points = row["loyalty_points"] + points_to_add

    try:
        cursor.execute(
            "UPDATE customers SET loyalty_points = %s WHERE customer_id = %s",
            (new_points, customer_id)
        )
        conn.commit()
        return jsonify({
            "message": "Loyalty points updated",
            "customer_id": customer_id,
            "new_loyalty_points": new_points
        })
    except Exception as e:
        conn.rollback()
        return jsonify({"error": "Failed to update loyalty points", "details": str(e)}), 500

# ----------------------------
if __name__ == "__main__":
    app.run(port=5004, debug=True)