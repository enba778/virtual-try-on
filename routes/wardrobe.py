from flask import Blueprint, jsonify, render_template, request
from flask_login import current_user, login_required

from extensions import db
from models import Product, WardrobeItem


wardrobe = Blueprint("wardrobe", __name__, url_prefix="/wardrobe")


@wardrobe.route("")
@login_required
def index():
    items = WardrobeItem.query.filter_by(user_id=current_user.id).order_by(WardrobeItem.saved_at.desc()).all()
    item_cards = [
        {"item": item, "product": db.session.get(Product, item.product_id)}
        for item in items
    ]
    return render_template("wardrobe.html", item_cards=item_cards)


@wardrobe.route("/remove", methods=["POST"])
@login_required
def remove():
    data = request.get_json(silent=True) or {}
    item_id = data.get("item_id")
    if not item_id:
        return jsonify({"error": "item_id is required"}), 400
    item = db.session.get(WardrobeItem, int(item_id))
    if item is None or item.user_id != current_user.id:
        return jsonify({"error": "Wardrobe item not found"}), 404
    db.session.delete(item)
    db.session.commit()
    return jsonify({"success": True})
