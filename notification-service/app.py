from flask import Flask, request, jsonify
import mysql.connector
import requests
from datetime import datetime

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
    cursor = conn.cursor()
except mysql.connector.Error as e:
    print(f"Database connection failed: {e}")
    exit(1)

# ----------------------------
# Send Notification
# POST /api/notifications/send
# ----------------------------
@app.route("/api/notifications/send", methods=["POST"])
def send_notification():
    data = request.get_json()
    order_id = data.get("order_id")

    if not order_id or not isinstance(order_id, int):
        return jsonify({"error": "Valid 'order_id' is required"}), 400

    try:
        # 1. Fetch order from Order Service
        order_resp = requests.get(f"http://localhost:5001/api/orders/{order_id}", timeout=5)
        if order_resp.status_code != 200:
            return jsonify({"error": "Order not found"}), 404
        order = order_resp.json()
        customer_id = order["customer_id"]
        products = order["products"]
        total_amount = order["total_amount"]

        # 2. Fetch customer from Customer Service
        customer_resp = requests.get(f"http://localhost:5004/api/customers/{customer_id}", timeout=5)
        if customer_resp.status_code != 200:
            return jsonify({"error": "Customer not found"}), 404
        customer = customer_resp.json()
        customer_name = customer["name"]
        customer_email = customer["email"]

        # 3. Compose notification message
        product_list = []
        for item in products:
            # Since products may be dict or list, handle both
            if isinstance(item, dict):
                pid = item.get("product_id", "N/A")
                qty = item.get("quantity", "N/A")
            else:
                # Fallback if products stored as [{'1': 2}, ...] — but your spec uses dict
                pid, qty = "Unknown", "Unknown"
            product_list.append(f"Product ID {pid} (Qty: {qty})")

        message_body = (
            f"Hello {customer_name},\n\n"
            f"Your order #{order_id} has been confirmed!\n"
            f"Items:\n" + "\n".join(product_list) + f"\n"
            f"Total Amount: ${total_amount:.2f}\n\n"
            f"Thank you for shopping with us!"
        )

        # 4. Log to database
        cursor.execute(
            "INSERT INTO notification_log (order_id, customer_id, notification_type, message) "
            "VALUES (%s, %s, %s, %s)",
            (order_id, customer_id, "order_confirmation", message_body)
        )
        conn.commit()

        # 5. Simulate email/SMS (print to console)
        print("\n" + "="*50)
        print("📧 EMAIL SENT (SIMULATED)")
        print(f"To: {customer_email}")
        print(f"Subject: Order #{order_id} Confirmation")
        print(f"Body:\n{message_body}")
        print("="*50 + "\n")

        return jsonify({
            "status": "notification_sent",
            "order_id": order_id,
            "customer_email": customer_email
        })

    except requests.exceptions.RequestException as e:
        return jsonify({"error": "Failed to reach dependent service", "details": str(e)}), 502
    except mysql.connector.Error as e:
        conn.rollback()
        return jsonify({"error": "Database error", "details": str(e)}), 500
    except Exception as e:
        return jsonify({"error": "Internal server error", "details": str(e)}), 500

# ----------------------------
if __name__ == "__main__":
    app.run(port=5005, debug=True)