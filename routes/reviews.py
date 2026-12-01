from flask import Blueprint, jsonify, render_template, request
from flask_login import current_user, login_required

from extensions import db
from models import Order, OrderItem, Review, User


reviews = Blueprint("reviews", __name__)


@reviews.route("/reviews/add", methods=["POST"])
@login_required
def add():
    data = request.get_json(silent=True) or request.form
    product_id = int(data.get("product_id", 0))
    rating = int(data.get("rating", 0))
    title = str(data.get("title", "")).strip()
    body = str(data.get("body", "")).strip()
    if rating < 1 or rating > 5:
        return jsonify({"error": "Rating must be between 1 and 5"}), 400
    if not title or not body:
        return jsonify({"error": "Title and body are required"}), 400

    verified = db.session.query(OrderItem).join(Order, Order.id == OrderItem.order_id).filter(
        Order.user_id == current_user.id,
        OrderItem.product_id == product_id,
        Order.status == "delivered",
    ).first() is not None
    review = Review.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    if review:
        review.rating = rating
        review.title = title
        review.body = body
        review.verified_purchase = verified
    else:
        review = Review(user_id=current_user.id, product_id=product_id, rating=rating,
                        title=title, body=body, verified_purchase=verified)
        db.session.add(review)
    db.session.commit()
    return jsonify({"success": True, "id": review.id, "verified_purchase": verified})


@reviews.route("/reviews/helpful", methods=["POST"])
@login_required
def helpful():
    data = request.get_json(silent=True) or {}
    review = db.session.get(Review, int(data.get("review_id", 0)))
    if not review:
        return jsonify({"error": "Review not found"}), 404
    review.helpful_count += 1
    db.session.commit()
    return jsonify({"success": True, "helpful_count": review.helpful_count})


@reviews.route("/reviews/delete", methods=["POST"])
@login_required
def delete():
    data = request.get_json(silent=True) or {}
    review = db.session.get(Review, int(data.get("review_id", 0)))
    if not review or review.user_id != current_user.id:
        return jsonify({"error": "Review not found"}), 404
    db.session.delete(review)
    db.session.commit()
    return jsonify({"success": True})


@reviews.route("/api/reviews/<int:product_id>")
def api_list(product_id):
    rows = Review.query.filter_by(product_id=product_id).order_by(Review.created_at.desc()).all()
    result = []
    for review in rows:
        user = db.session.get(User, review.user_id)
        result.append({
            "id": review.id,
            "username": user.name if user else "Anonymous",
            "rating": review.rating,
            "title": review.title,
            "body": review.body,
            "verified_purchase": review.verified_purchase,
            "helpful_count": review.helpful_count,
            "created_at": review.created_at.isoformat(),
        })
    return jsonify(result)
