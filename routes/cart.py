from flask import Blueprint, jsonify, render_template, request
from flask_login import current_user, login_required

from extensions import db
from models import Cart, Product, ProductSize


cart = Blueprint("cart", __name__)


def cart_count():
    return sum(item.quantity for item in Cart.query.filter_by(user_id=current_user.id).all()) if current_user.is_authenticated else 0


@cart.route("/cart")
@login_required
def index():
    items = Cart.query.filter_by(user_id=current_user.id).all()
    rows = [{"item": item, "product": db.session.get(Product, item.product_id)} for item in items]
    subtotal = sum(db.session.get(Product, item.product_id).price * item.quantity for item in items)
    return render_template("cart.html", rows=rows, subtotal=subtotal, item_count=cart_count())


@cart.route("/api/cart/add", methods=["POST"])
@cart.route("/add", methods=["POST"])
@login_required
def add():
    data = request.get_json(silent=True) or request.form
    product_id = int(data.get("product_id", 0))
    color = str(data.get("color", "")).strip()
    size = str(data.get("size", "")).strip().upper()
    quantity = max(int(data.get("quantity", 1)), 1)
    product = db.session.get(Product, product_id)
    if not product or not product.is_active:
        return jsonify({"error": "Product not found"}), 404
    variant = next((s for s in product.sizes if s.size_label.upper() == size and s.stock_qty >= quantity), None)
    if not size or not variant:
        return jsonify({"error": "Selected size is unavailable"}), 400
    item = Cart.query.filter_by(user_id=current_user.id, product_id=product_id, color=color, size=size).first()
    if item:
        item.quantity += quantity
    else:
        db.session.add(Cart(user_id=current_user.id, product_id=product_id, color=color, size=size, quantity=quantity))
    db.session.commit()
    return jsonify({"success": True, "cart_count": cart_count(), "message": "Added to cart"})


@cart.route("/api/cart/update", methods=["POST"])
@login_required
def update():
    data = request.get_json(silent=True) or request.form
    item = db.session.get(Cart, int(data.get("cart_item_id", 0)))
    if not item or item.user_id != current_user.id:
        return jsonify({"error": "Cart item not found"}), 404
    quantity = int(data.get("quantity", 0))
    if quantity <= 0:
        db.session.delete(item)
    else:
        item.quantity = quantity
    db.session.commit()
    count = cart_count()
    total = sum(db.session.get(Product, row.product_id).price * row.quantity for row in Cart.query.filter_by(user_id=current_user.id).all())
    return jsonify({"success": True, "new_total": total, "cart_count": count})


@cart.route("/api/cart/remove", methods=["POST"])
@login_required
def remove():
    data = request.get_json(silent=True) or request.form
    item = db.session.get(Cart, int(data.get("cart_item_id", 0)))
    if not item or item.user_id != current_user.id:
        return jsonify({"error": "Cart item not found"}), 404
    db.session.delete(item)
    db.session.commit()
    return jsonify({"success": True, "cart_count": cart_count()})


@cart.route("/api/cart/count")
@login_required
def count():
    return jsonify({"count": cart_count()})
