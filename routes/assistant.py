from flask import Blueprint, jsonify, render_template, request

from models import Product, ProductSize


assistant = Blueprint("assistant", __name__, url_prefix="/assistant")


@assistant.route("")
def index():
    return render_template("assistant.html")


@assistant.route("/recommend", methods=["POST"])
def recommend():
    data = request.get_json(silent=True) if request.is_json else request.form
    occasion = (data.get("occasion") or "").strip()
    gender = (data.get("gender") or "").strip()
    color = (data.get("color_preference") or "").strip()
    size = (data.get("size") or "").strip().upper()
    budget_min = data.get("budget_min", type=float) if hasattr(data, "get") and hasattr(data, "getlist") else data.get("budget_min")
    budget_max = data.get("budget_max", type=float) if hasattr(data, "get") and hasattr(data, "getlist") else data.get("budget_max")

    try:
        budget_min = float(budget_min) if budget_min not in (None, "") else None
        budget_max = float(budget_max) if budget_max not in (None, "") else None
    except (TypeError, ValueError):
        return jsonify({"error": "Budget values must be numbers"}), 400

    query = Product.query.filter_by(is_active=True)
    if gender:
        query = query.filter(Product.gender.ilike(gender))
    if occasion:
        query = query.filter(Product.occasion_tags.ilike(f"%{occasion}%"))
    if size:
        query = query.filter(Product.sizes.any(
            (ProductSize.size_label.ilike(size)) & (ProductSize.stock_qty > 0)
        ))
    if budget_min is not None:
        query = query.filter(Product.price >= budget_min)
    if budget_max is not None:
        query = query.filter(Product.price <= budget_max)

    ranked = []
    for product in query.all():
        score = 0
        reasons = []
        product_colors = [item.color_name.lower() for item in product.colors]
        if color and any(color.lower() in name or name in color.lower() for name in product_colors):
            score += 30
            reasons.append("matches your preferred color")
        if occasion and occasion.lower() in product.occasion_tags.lower():
            score += 25
            reasons.append("suitable for your occasion")
        if gender and gender.lower() in product.gender.lower():
            score += 20
            reasons.append("matches your selected gender")
        if size and any(item.size_label.upper() == size and item.stock_qty > 0 for item in product.sizes):
            score += 15
            reasons.append("available in your size")
        if (budget_min is None or product.price >= budget_min) and (budget_max is None or product.price <= budget_max):
            score += 10
            reasons.append("within budget")
        ranked.append({
            "id": product.id,
            "name": product.name,
            "category": product.category,
            "gender": product.gender,
            "price": product.price,
            "primary_image": next((image.path for image in product.images if image.is_primary), None),
            "score": score,
            "reason": "; ".join(reasons) if reasons else "available product with your selected preferences",
        })

    ranked.sort(key=lambda item: item["score"], reverse=True)
    return jsonify({"products": ranked[:8]})
