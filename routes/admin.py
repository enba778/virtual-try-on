from flask import Blueprint, redirect, render_template, request, url_for

from extensions import db
from models import Order, OrderItem, User
from utils.decorators import admin_required


admin = Blueprint("admin", __name__, url_prefix="/admin")


@admin.route("/orders")
@admin_required
def orders():
    status = request.args.get("status", "")
    query = Order.query
    if status:
        query = query.filter_by(status=status)
    page = request.args.get("page", 1, type=int)
    pagination = query.order_by(Order.created_at.desc()).paginate(page=max(page, 1), per_page=20, error_out=False)
    return render_template("admin/orders.html", pagination=pagination, status=status)


@admin.route("/orders/<int:order_id>")
@admin_required
def order_detail(order_id):
    order = db.session.get(Order, order_id)
    if not order:
        return render_template("errors/404.html"), 404
    items = OrderItem.query.filter_by(order_id=order.id).all()
    user = db.session.get(User, order.user_id)
    return render_template("admin/order_detail.html", order=order, items=items, user=user)


@admin.route("/orders/<int:order_id>/status", methods=["POST"])
@admin_required
def update_status(order_id):
    order = db.session.get(Order, order_id)
    status = request.form.get("status", "")
    if not order:
        return render_template("errors/404.html"), 404
    if status not in {"pending", "confirmed", "shipped", "delivered", "cancelled"}:
        return render_template("errors/404.html"), 400
    order.status = status
    db.session.commit()
    return redirect(url_for("admin.orders", status=status))
