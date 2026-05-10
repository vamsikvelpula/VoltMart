import os
import re
from functools import wraps

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, abort,
)
from werkzeug.security import generate_password_hash, check_password_hash

from database import get_db, close_db, init_db

app = Flask(__name__)
app.secret_key = os.environ.get("SHOP_SECRET", "dev-secret-change-me")
app.teardown_appcontext(close_db)

CATEGORIES = ["Smartphones", "Laptops", "Accessories", "Internet"]
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please sign in to continue.", "info")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


@app.context_processor
def inject_globals():
    cart_count = 0
    if "user_id" in session:
        row = get_db().execute(
            "SELECT COALESCE(SUM(quantity), 0) AS n FROM cart_items WHERE user_id = ?",
            (session["user_id"],),
        ).fetchone()
        cart_count = row["n"]
    return {
        "categories": CATEGORIES,
        "current_user_email": session.get("email"),
        "cart_count": cart_count,
    }


# ---- Auth ----

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")

        if not EMAIL_RE.match(email):
            flash("Please enter a valid email address.", "error")
        elif len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
        elif password != confirm:
            flash("Passwords do not match.", "error")
        else:
            db = get_db()
            existing = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
            if existing:
                flash("An account with this email already exists.", "error")
            else:
                db.execute(
                    "INSERT INTO users (email, password_hash) VALUES (?, ?)",
                    (email, generate_password_hash(password)),
                )
                db.commit()
                user = db.execute("SELECT id, email FROM users WHERE email = ?", (email,)).fetchone()
                session["user_id"] = user["id"]
                session["email"] = user["email"]
                flash("Welcome! Your account has been created.", "success")
                return redirect(url_for("home"))
    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute(
            "SELECT id, email, password_hash FROM users WHERE email = ?", (email,)
        ).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["email"] = user["email"]
            flash("Signed in successfully.", "success")
            next_url = request.args.get("next") or url_for("home")
            return redirect(next_url)
        flash("Invalid email or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("home"))


# ---- Browsing ----

@app.route("/")
def home():
    db = get_db()
    featured = db.execute(
        "SELECT * FROM products ORDER BY RANDOM() LIMIT 8"
    ).fetchall()
    return render_template("home.html", featured=featured)


@app.route("/category/<name>")
def category(name):
    if name not in CATEGORIES:
        abort(404)
    products = get_db().execute(
        "SELECT * FROM products WHERE category = ? ORDER BY price",
        (name,),
    ).fetchall()
    return render_template("category.html", category=name, products=products)


@app.route("/product/<int:pid>")
def product(pid):
    p = get_db().execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
    if not p:
        abort(404)
    return render_template("product.html", p=p)


# ---- Cart ----

@app.route("/cart/add/<int:pid>", methods=["POST"])
@login_required
def cart_add(pid):
    qty = max(1, int(request.form.get("quantity", 1)))
    db = get_db()
    p = db.execute("SELECT id FROM products WHERE id = ?", (pid,)).fetchone()
    if not p:
        abort(404)
    db.execute(
        """
        INSERT INTO cart_items (user_id, product_id, quantity)
        VALUES (?, ?, ?)
        ON CONFLICT(user_id, product_id) DO UPDATE SET quantity = quantity + excluded.quantity
        """,
        (session["user_id"], pid, qty),
    )
    db.commit()
    flash("Added to cart.", "success")
    return redirect(request.referrer or url_for("cart"))


@app.route("/cart")
@login_required
def cart():
    items = get_db().execute(
        """
        SELECT ci.id AS cart_id, ci.quantity, p.id AS pid, p.name, p.price, p.image_url, p.category
        FROM cart_items ci JOIN products p ON p.id = ci.product_id
        WHERE ci.user_id = ?
        """,
        (session["user_id"],),
    ).fetchall()
    total = sum(i["price"] * i["quantity"] for i in items)
    return render_template("cart.html", items=items, total=total)


@app.route("/cart/update/<int:cart_id>", methods=["POST"])
@login_required
def cart_update(cart_id):
    qty = int(request.form.get("quantity", 1))
    db = get_db()
    if qty <= 0:
        db.execute(
            "DELETE FROM cart_items WHERE id = ? AND user_id = ?",
            (cart_id, session["user_id"]),
        )
    else:
        db.execute(
            "UPDATE cart_items SET quantity = ? WHERE id = ? AND user_id = ?",
            (qty, cart_id, session["user_id"]),
        )
    db.commit()
    return redirect(url_for("cart"))


@app.route("/cart/remove/<int:cart_id>", methods=["POST"])
@login_required
def cart_remove(cart_id):
    db = get_db()
    db.execute(
        "DELETE FROM cart_items WHERE id = ? AND user_id = ?",
        (cart_id, session["user_id"]),
    )
    db.commit()
    return redirect(url_for("cart"))


# ---- Checkout ----

@app.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    db = get_db()
    items = db.execute(
        """
        SELECT ci.quantity, p.id AS pid, p.name, p.price
        FROM cart_items ci JOIN products p ON p.id = ci.product_id
        WHERE ci.user_id = ?
        """,
        (session["user_id"],),
    ).fetchall()
    if not items:
        flash("Your cart is empty.", "info")
        return redirect(url_for("cart"))

    total = sum(i["price"] * i["quantity"] for i in items)

    if request.method == "POST":
        address = request.form.get("address", "").strip()
        if not address:
            flash("Please enter a shipping address.", "error")
        else:
            cur = db.execute(
                "INSERT INTO orders (user_id, total, shipping_address) VALUES (?, ?, ?)",
                (session["user_id"], total, address),
            )
            order_id = cur.lastrowid
            for i in items:
                db.execute(
                    "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (?, ?, ?, ?)",
                    (order_id, i["pid"], i["quantity"], i["price"]),
                )
            db.execute("DELETE FROM cart_items WHERE user_id = ?", (session["user_id"],))
            db.commit()
            return redirect(url_for("order_confirmation", order_id=order_id))

    return render_template("checkout.html", items=items, total=total)


@app.route("/order/<int:order_id>")
@login_required
def order_confirmation(order_id):
    db = get_db()
    order = db.execute(
        "SELECT * FROM orders WHERE id = ? AND user_id = ?",
        (order_id, session["user_id"]),
    ).fetchone()
    if not order:
        abort(404)
    items = db.execute(
        """
        SELECT oi.quantity, oi.unit_price, p.name
        FROM order_items oi JOIN products p ON p.id = oi.product_id
        WHERE oi.order_id = ?
        """,
        (order_id,),
    ).fetchall()
    return render_template("order.html", order=order, items=items)


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=8000)
