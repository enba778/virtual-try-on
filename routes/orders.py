from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from extensions import db
from models import Cart, Order, OrderItem, Product


orders = Blueprint("orders", __name__, url_prefix="/orders")


@orders.route("/checkout")
@login_required
def checkout():
    items = Cart.query.filter_by(user_id=current_user.id).all()
    if not items:
        flash("Your cart is empty.")
        return redirect(url_for("cart.index"))
    rows = [{"item": item, "product": db.session.get(Product, item.product_id)} for item in items]
    subtotal = sum(row["product"].price * row["item"].quantity for row in rows)
    return render_template("orders/checkout.html", rows=rows, subtotal=subtotal)


@orders.route("/place", methods=["POST"])
@login_required
def place():
    required = ["shipping_name", "shipping_address", "shipping_city", "shipping_state", "shipping_pincode", "shipping_phone", "payment_method"]
    values = {key: request.form.get(key, "").strip() for key in required}
    if any(not value for value in values.values()) or values["payment_method"] not in {"cod", "online"}:
        flash("Complete all required shipping fields and choose a payment method.")
        return redirect(url_for("orders.checkout"))
    items = Cart.query.filter_by(user_id=current_user.id).all()
    if not items:
        flash("Your cart is empty.")
        return redirect(url_for("cart.index"))
    total = sum(db.session.get(Product, item.product_id).price * item.quantity for item in items)
    online = values["payment_method"] == "online"
    order = Order(
        user_id=current_user.id,
        status="confirmed" if online else "pending",
        total_amount=total,
        shipping_name=values["shipping_name"],
        shipping_address=values["shipping_address"],
        shipping_city=values["shipping_city"],
        shipping_state=values["shipping_state"],
        shipping_pincode=values["shipping_pincode"],
        shipping_phone=values["shipping_phone"],
        payment_method=values["payment_method"],
        payment_status="paid" if online else "pending",
        notes=request.form.get("notes", "").strip(),
    )
    db.session.add(order)
    db.session.flush()
    for item in items:
        product = db.session.get(Product, item.product_id)
        db.session.add(OrderItem(order_id=order.id, product_id=item.product_id, color=item.color, size=item.size,
                                 quantity=item.quantity, unit_price=product.price, total_price=product.price * item.quantity))
    for item in items:
        db.session.delete(item)
    db.session.commit()
    return redirect(url_for("orders.confirmation", order_id=order.id))


@orders.route("/<int:order_id>/confirmation")
@login_required
def confirmation(order_id):
    order = db.session.get(Order, order_id)
    if not order or order.user_id != current_user.id:
        return render_template("errors/404.html"), 404
    items = OrderItem.query.filter_by(order_id=order.id).all()
    rows = [{"item": item, "product": db.session.get(Product, item.product_id)} for item in items]
    return render_template("orders/confirmation.html", order=order, rows=rows)


@orders.route("/history")
@login_required
def history():
    user_orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
    counts = {order.id: len(OrderItem.query.filter_by(order_id=order.id).all()) for order in user_orders}
    return render_template("orders/history.html", user_orders=user_orders, counts=counts)


@orders.route("/<int:order_id>")
@login_required
def detail(order_id):
    order = db.session.get(Order, order_id)
    if not order or order.user_id != current_user.id:
        return render_template("errors/404.html"), 404
    items = OrderItem.query.filter_by(order_id=order.id).all()
    rows = [{"item": item, "product": db.session.get(Product, item.product_id)} for item in items]
    return render_template("orders/detail.html", order=order, rows=rows)


@orders.route("/<int:order_id>/cancel", methods=["POST"])
@login_required
def cancel(order_id):
    order = db.session.get(Order, order_id)
    if not order or order.user_id != current_user.id:
        return jsonify({"error": "Order not found"}), 404
    if order.status not in {"pending", "confirmed"}:
        return jsonify({"error": "This order cannot be cancelled"}), 400
    order.status = "cancelled"
    db.session.commit()
    return jsonify({"success": True})
