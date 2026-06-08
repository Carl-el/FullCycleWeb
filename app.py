from flask import Flask, render_template, request, redirect
import sqlite3
import uuid
from datetime import datetime

app = Flask(__name__)

# ======================================================
# PACKAGE PRICING
# ======================================================

STANDARD_RATE = 88
PREMIUM_RATE = 130
EXPRESS_RATE = 180

SPECIAL_MIN = 1400
SPECIAL_MAX = 2800

IRONING_PRICE = 100

# ======================================================
# COMFORTER PRICING
# ======================================================

COMFORTER_6X6 = 800
COMFORTER_5X6 = 800
COMFORTER_4X5 = 700

# ======================================================
# DATABASE
# ======================================================

conn = sqlite3.connect(
    "laundromat.db",
    check_same_thread=False
)

cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY,
    customer_name TEXT,
    phone TEXT,
    laundry_type TEXT,
    comforter_size TEXT,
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


def calculate_price(
    weight,
    package,
    ironing,
    laundry_type,
    comforter_size
):

    if laundry_type == "Comforter":

        if comforter_size == "6x6":
            price = COMFORTER_6X6

        elif comforter_size == "5x6":
            price = COMFORTER_5X6

        elif comforter_size == "4x5":
            price = COMFORTER_4X5

        else:
            price = 0

    else:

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
# HOME
# ======================================================

@app.route("/")
def index():

    cursor.execute("""
    SELECT *
    FROM orders
    WHERE payment_status='🔴 Unpaid'
    ORDER BY created_at DESC
    """)

    orders = cursor.fetchall()

    return render_template(
        "index.html",
        orders=orders
    )

# ======================================================
# ADD ORDER
# ======================================================

@app.route("/add", methods=["POST"])
def add_order():

    name = request.form["customer_name"]
    phone = request.form["phone"]

    laundry_type = request.form["laundry_type"]
    comforter_size = request.form["comforter_size"]

    package = request.form["package"]
    ironing = request.form["ironing"]

    items = int(request.form["items"])

    due_date = request.form["due_date"]
    due_clock = request.form["due_time"]

    if laundry_type == "Comforter":
        weight = 0
    else:
        weight = float(request.form["weight"])

    due_time = f"{due_date} {due_clock}"

    price = calculate_price(
        weight,
        package,
        ironing,
        laundry_type,
        comforter_size
    )

    order_id = generate_id()

    created_at = datetime.now().strftime(
        "%Y-%m-%d %H:%M"
    )

    cursor.execute("""
    INSERT INTO orders VALUES (
        ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
    )
    """, (
        order_id,
        name,
        phone,
        laundry_type,
        comforter_size,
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

    return redirect("/")

# ======================================================
# READY
# ======================================================

@app.route("/ready/<order_id>")
def mark_ready(order_id):

    cursor.execute("""
    UPDATE orders
    SET order_status='🟢 Ready'
    WHERE id=?
    """, (order_id,))

    conn.commit()

    return redirect("/")

# ======================================================
# PAID
# ======================================================

@app.route("/paid/<order_id>", methods=["POST"])
def mark_paid(order_id):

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

    return redirect("/")

# ======================================================
# PAYMENTS
# ======================================================

@app.route("/payments")
def payments():

    cursor.execute("""
    SELECT *
    FROM orders
    WHERE payment_status='🟢 Paid'
    ORDER BY created_at DESC
    """)

    orders = cursor.fetchall()

    return render_template(
        "payments.html",
        orders=orders
    )

# ======================================================
# DASHBOARD
# ======================================================

@app.route("/dashboard")
def dashboard():

    cursor.execute("""
    SELECT COUNT(*)
    FROM orders
    """)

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
# RUN
# ======================================================

if __name__ == "__main__":
    app.run(debug=True)
