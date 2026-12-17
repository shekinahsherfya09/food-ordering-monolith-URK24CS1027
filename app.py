
import os
import sqlite3
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, g
)
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "food-ordering-demo-secret-key")

DATABASE = "food_ordering.db"


# Database connection
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


# Create database tables and sample data
def init_db():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row

    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS restaurants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            location TEXT
        );

        CREATE TABLE IF NOT EXISTS menu_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            restaurant_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            description TEXT,
            price REAL NOT NULL,
            FOREIGN KEY (restaurant_id) REFERENCES restaurants(id)
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            total REAL NOT NULL,
            payment_method TEXT,
            payment_status TEXT,
            delivery_status TEXT,
            order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            menu_item_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(id),
            FOREIGN KEY (menu_item_id) REFERENCES menu_items(id)
        );
    """)

    # Insert sample restaurants and menu items only once
    restaurant_count = db.execute(
        "SELECT COUNT(*) FROM restaurants"
    ).fetchone()[0]

    if restaurant_count == 0:
        db.execute(
            "INSERT INTO restaurants (name, description, location) VALUES (?, ?, ?)",
            ("Karunya Food Court", "Fresh meals and snacks for everyone.", "Campus")
        )

        db.execute(
            "INSERT INTO restaurants (name, description, location) VALUES (?, ?, ?)",
            ("Food Corner", "Delicious meals at affordable prices.", "Near Campus")
        )

        db.execute(
            "INSERT INTO restaurants (name, description, location) VALUES (?, ?, ?)",
            ("Spice Hub", "Enjoy tasty Indian food.", "Main Road")
        )

        db.executemany(
            """INSERT INTO menu_items
               (restaurant_id, name, description, price)
               VALUES (?, ?, ?, ?)""",
            [
                (1, "Veg Fried Rice", "Fresh vegetable fried rice.", 100),
                (1, "Paneer Sandwich", "Grilled sandwich with paneer.", 80),
                (1, "Cold Coffee", "Chilled coffee drink.", 60),
                (2, "Veg Burger", "Burger with fresh vegetables.", 90),
                (2, "French Fries", "Crispy potato fries.", 70),
                (2, "Pizza", "Cheese and vegetable pizza.", 150),
                (3, "Masala Dosa", "Crispy dosa with potato masala.", 80),
                (3, "Veg Meals", "Traditional vegetarian meals.", 120),
                (3, "Paneer Butter Masala", "Paneer cooked in rich gravy.", 160)
            ]
        )

    db.commit()
    db.close()


# Home page
@app.route("/")
def home():
    db = get_db()
    restaurants = db.execute(
        "SELECT * FROM restaurants"
    ).fetchall()

    return render_template("home.html", restaurants=restaurants)


# User registration
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill in all the fields.")
            return redirect(url_for("register"))

        db = get_db()

        try:
            db.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, generate_password_hash(password))
            )
            db.commit()

            user = db.execute(
                "SELECT * FROM users WHERE email = ?", (email,)
            ).fetchone()

            session["user_id"] = user["id"]
            session["user_name"] = user["name"]

            flash("Registration successful!")
            return redirect(url_for("home"))

        except sqlite3.IntegrityError:
            flash("This email is already registered.")

    return render_template("register.html")


# User login
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            flash("Login successful!")
            return redirect(url_for("home"))

        flash("Invalid email or password.")

    return render_template("register.html", login_mode=True)


# User logout
@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("home"))


# Display restaurant menu
@app.route("/menu/<int:restaurant_id>")
def menu(restaurant_id):
    db = get_db()

    restaurant = db.execute(
        "SELECT * FROM restaurants WHERE id = ?",
        (restaurant_id,)
    ).fetchone()

    if restaurant is None:
        flash("Restaurant not found.")
        return redirect(url_for("home"))

    menu_items = db.execute(
        "SELECT * FROM menu_items WHERE restaurant_id = ?",
        (restaurant_id,)
    ).fetchall()

    return render_template(
        "menu.html",
        restaurant=restaurant,
        menu_items=menu_items
    )


# Add item to cart
@app.route("/add_to_cart/<int:item_id>", methods=["POST"])
def add_to_cart(item_id):
    db = get_db()

    item = db.execute(
        "SELECT * FROM menu_items WHERE id = ?",
        (item_id,)
    ).fetchone()

    if item is None:
        flash("Menu item not found.")
        return redirect(url_for("home"))

    quantity = request.form.get("quantity", 1, type=int)
    quantity = max(1, quantity)

    cart = session.get("cart", {})
    item_key = str(item_id)

    cart[item_key] = cart.get(item_key, 0) + quantity
    session["cart"] = cart

    flash("Item added to cart!")
    return redirect(url_for("menu", restaurant_id=item["restaurant_id"]))


# View shopping cart
@app.route("/cart")
def cart():
    db = get_db()
    cart_data = session.get("cart", {})
    cart_items = []
    total = 0

    for item_id, quantity in cart_data.items():
        item = db.execute(
            "SELECT * FROM menu_items WHERE id = ?",
            (item_id,)
        ).fetchone()

        if item:
            subtotal = item["price"] * quantity

            cart_items.append({
                "id": item["id"],
                "name": item["name"],
                "price": item["price"],
                "quantity": quantity,
                "subtotal": subtotal
            })

            total += subtotal

    return render_template(
        "cart.html",
        cart_items=cart_items,
        total=total
    )


# Update or remove cart item
@app.route("/update_cart/<int:item_id>", methods=["POST"])
def update_cart(item_id):
    quantity = request.form.get("quantity", 0, type=int)

    cart_data = session.get("cart", {})
    item_key = str(item_id)

    if quantity <= 0:
        cart_data.pop(item_key, None)
    else:
        cart_data[item_key] = quantity

    session["cart"] = cart_data
    return redirect(url_for("cart"))


# Place order with demonstration payment
@app.route("/place_order", methods=["POST"])
def place_order():
    if "user_id" not in session:
        flash("Please register or log in before placing an order.")
        return redirect(url_for("register"))

    cart_data = session.get("cart", {})

    if not cart_data:
        flash("Your cart is empty.")
        return redirect(url_for("cart"))

    db = get_db()
    order_items = []
    total = 0

    for item_id, quantity in cart_data.items():
        item = db.execute(
            "SELECT * FROM menu_items WHERE id = ?",
            (item_id,)
        ).fetchone()

        if item:
            subtotal = item["price"] * quantity
            total += subtotal
            order_items.append((item["id"], quantity, item["price"]))

    if not order_items:
        flash("No valid items found in your cart.")
        return redirect(url_for("cart"))

    cursor = db.execute(
        """INSERT INTO orders
           (user_id, total, payment_method, payment_status, delivery_status)
           VALUES (?, ?, ?, ?, ?)""",
        (
            session["user_id"],
            total,
            "Demo Payment",
            "Payment Successful (Demo)",
            "Order Placed"
        )
    )

    order_id = cursor.lastrowid

    for item_id, quantity, price in order_items:
        db.execute(
            """INSERT INTO order_items
               (order_id, menu_item_id, quantity, price)
               VALUES (?, ?, ?, ?)""",
            (order_id, item_id, quantity, price)
        )

    db.commit()
    session.pop("cart", None)

    flash("Your order has been placed successfully!")
    return redirect(url_for("order_detail", order_id=order_id))


# View all orders of the logged-in user
@app.route("/orders")
def orders():
    if "user_id" not in session:
        flash("Please log in to view your orders.")
        return redirect(url_for("login"))

    db = get_db()

    user_orders = db.execute(
        """SELECT * FROM orders
           WHERE user_id = ?
           ORDER BY order_date DESC""",
        (session["user_id"],)
    ).fetchall()

    return render_template("orders.html", orders=user_orders)


# View individual order details
@app.route("/order/<int:order_id>")
def order_detail(order_id):
    if "user_id" not in session:
        flash("Please log in to view order details.")
        return redirect(url_for("login"))

    db = get_db()

    order = db.execute(
        "SELECT * FROM orders WHERE id = ? AND user_id = ?",
        (order_id, session["user_id"])
    ).fetchone()

    if order is None:
        flash("Order not found.")
        return redirect(url_for("orders"))

    items = db.execute(
        """SELECT menu_items.name, order_items.quantity,
                  order_items.price
           FROM order_items
           JOIN menu_items ON order_items.menu_item_id = menu_items.id
           WHERE order_items.order_id = ?""",
        (order_id,)
    ).fetchall()

    return render_template(
        "order_detail.html",
        order=order,
        items=items
    )


# Initialize database when the application starts
init_db()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", debug=False, port=port)
