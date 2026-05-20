from flask import Flask, render_template, request, redirect
import sqlite3
import uuid
from datetime import datetime

app = Flask(__name__)

# ======================================================
# PRICING
# ======================================================

STANDARD_RATE = 130
PREMIUM_RATE = 180
EXPRESS_RATE = 220

SPECIAL_MIN = 1400
SPECIAL_MAX = 2800

IRONING_PRICE = 100

# ======================================================
# DATABASE
# ======================================================

conn = sqlite3.connect("laundromat.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY,
    customer_name TEXT,
    phone TEXT,
    weight REAL,
    items INTEGER,
    package TEXT,
    ironing TEXT,
    price REAL,
    payment_status TEXT,
    payment_method TEXT,
    order_status TEXT,
    created_at TEXT,
    due_time TEXT
)
""")

conn.commit()

# ======================================================
# HELPERS
# ======================================================

def generate_id():
    return str(uuid.uuid4())[:8]


def calculate_price(weight, package, ironing):

    if package == "Standard Package":
        price = weight * STANDARD_RATE

    elif package == "Premium Package":
        price = weight * PREMIUM_RATE

    elif package == "Express Package":
        price = weight * EXPRESS_RATE

    elif package == "Special Client / Home Bundle":

        if weight <= 10:
            price = SPECIAL_MIN

        elif weight >= 20:
            price = SPECIAL_MAX

        else:
            extra = (weight - 10) * 140
            price = SPECIAL_MIN + extra

    else:
        price = 0

    if ironing == "Yes":
        price += IRONING_PRICE

    return round(price, 2)

# ======================================================
# DASHBOARD
# ======================================================

@app.route("/")
def dashboard():

    cursor.execute("SELECT COUNT(*) FROM orders")
    total_orders = cursor.fetchone()[0]

    cursor.execute("""
    SELECT COUNT(*)
    FROM orders
    WHERE payment_status='🔴 Unpaid'
    """)

    active_orders = cursor.fetchone()[0]

    cursor.execute("""
    SELECT SUM(price)
    FROM orders
    WHERE payment_status='🟢 Paid'
    """)

    revenue = cursor.fetchone()[0]

    if revenue is None:
        revenue = 0

    return render_template(
        "dashboard.html",
        total_orders=total_orders,
        active_orders=active_orders,
        revenue=revenue
    )

# ======================================================
# NEW ORDER
# ======================================================

@app.route("/new", methods=["GET", "POST"])
def new_order():

    if request.method == "POST":

        customer_name = request.form["customer_name"]
        phone = request.form["phone"]

        weight = float(request.form["weight"])
        items = int(request.form["items"])

        package = request.form["package"]
        ironing = request.form["ironing"]

        due_date = request.form["due_date"]
        due_clock = request.form["due_time"]

        due_time = f"{due_date} {due_clock}"

        price = calculate_price(
            weight,
            package,
            ironing
        )

        order_id = generate_id()

        created_at = datetime.now().strftime(
            "%Y-%m-%d %H:%M"
        )

        cursor.execute("""
        INSERT INTO orders VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
        )
        """, (
            order_id,
            customer_name,
            phone,
            weight,
            items,
            package,
            ironing,
            price,
            "🔴 Unpaid",
            "",
            "🟡 Unprocessed",
            created_at,
            due_time
        ))

        conn.commit()

        return redirect("/orders")

    return render_template("new_order.html")

# ======================================================
# ACTIVE ORDERS
# ======================================================

@app.route("/orders")
def orders():

    search = request.args.get("search", "")

    cursor.execute("""
    SELECT *
    FROM orders
    WHERE payment_status='🔴 Unpaid'
    AND (
        id LIKE ?
        OR phone LIKE ?
    )
    """, (
        f"%{search}%",
        f"%{search}%"
    ))

    rows = cursor.fetchall()

    return render_template(
        "orders.html",
        orders=rows
    )

# ======================================================
# MARK READY
# ======================================================

@app.route("/ready/<order_id>")
def ready(order_id):

    cursor.execute("""
    UPDATE orders
    SET order_status='🟢 Ready'
    WHERE id=?
    """, (order_id,))

    conn.commit()

    return redirect("/orders")

# ======================================================
# MARK PAID
# ======================================================

@app.route("/paid/<order_id>", methods=["POST"])
def paid(order_id):

    payment_method = request.form["payment_method"]

    cursor.execute("""
    UPDATE orders
    SET payment_status='🟢 Paid',
        payment_method=?
    WHERE id=?
    """, (
        payment_method,
        order_id
    ))

    conn.commit()

    return redirect("/orders")

# ======================================================
# PAYMENTS
# ======================================================

@app.route("/payments")
def payments():

    cursor.execute("""
    SELECT
        id,
        customer_name,
        phone,
        price,
        payment_method,
        created_at
    FROM orders
    WHERE payment_status='🟢 Paid'
    """)

    rows = cursor.fetchall()

    return render_template(
        "payments.html",
        payments=rows
    )

# ======================================================
# RUN APP
# ======================================================

if __name__ == "__main__":
    app.run(debug=True)