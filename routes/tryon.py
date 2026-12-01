import uuid
from pathlib import Path

from flask import Blueprint, current_app, jsonify, render_template, request, send_from_directory, abort
from flask_login import current_user, login_required
from PIL import Image

from extensions import db
from models import Product, TryOnSession, WardrobeItem
from services.vision import (
    analyze_clothing_photo,
    analyze_user_photo,
    calculate_color_match,
    calculate_fit_score,
    find_similar_products,
    generate_recommendations,
)


tryon = Blueprint("tryon", __name__, url_prefix="/tryon")
ALLOWED = {"png", "jpg", "jpeg"}


def save_upload(upload):
    if not upload or not upload.filename:
        raise ValueError("An image file is required")
    extension = upload.filename.rsplit(".", 1)[-1].lower() if "." in upload.filename else ""
    if extension not in ALLOWED:
        raise ValueError("Only PNG, JPG, and JPEG images are accepted")
    if upload.content_length and upload.content_length > current_app.config["MAX_CONTENT_LENGTH"]:
        raise ValueError("Image is too large (maximum 5 MB)")
    folder = Path(current_app.config["UPLOAD_FOLDER"]) / "tryon"
    folder.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.{extension}"
    path = folder / filename
    upload.save(path)
    try:
        with Image.open(path) as image:
            image.verify()
        with Image.open(path) as image:
            if max(image.size) < 200:
                path.unlink(missing_ok=True)
                raise ValueError("Image resolution is too small")
    except (OSError, ValueError) as error:
        path.unlink(missing_ok=True)
        if isinstance(error, ValueError) and str(error):
            raise
        raise ValueError("Could not decode the uploaded image")
    return str(path)


@tryon.route("/studio")
@login_required
def studio():
    products = Product.query.filter_by(is_active=True).order_by(Product.name.asc()).all()
    return render_template("tryon/studio.html", products=products)


@tryon.route("/analyze", methods=["POST"])
@login_required
def analyze():
    mode = request.form.get("mode", "")
    if mode not in {"user_photo", "clothing_photo"}:
        return jsonify({"error": "Choose a valid analysis mode"}), 400

    try:
        if mode == "user_photo":
            product_id = request.form.get("product_id", type=int)
            user_size = request.form.get("user_size", "").strip().upper()
            if not product_id:
                raise ValueError("Select a product")
            if user_size not in {"XS", "S", "M", "L", "XL", "XXL"}:
                raise ValueError("Enter a valid size")
            product = db.session.get(Product, product_id)
            if product is None or not product.is_active:
                raise ValueError("Product not found")

            photo_path = save_upload(request.files.get("user_photo"))
            user_data = analyze_user_photo(photo_path)
            first_color = product.colors[0].color_name if product.colors else "grey"
            fit_score = calculate_fit_score(user_data, product, user_size)
            color_score = calculate_color_match(
                user_data["dominant_colors"],
                request.form.get("user_color_preference", "").strip() or first_color,
            )
            overall = round((fit_score * 0.55 + color_score * 0.45), 1)
            available = [size for size in product.sizes if size.stock_qty > 0]
            exact = next((size.size_label for size in available if size.size_label.upper() == user_size), None)
            size_recommendation = exact or "Check available sizes"
            recommendations = generate_recommendations(fit_score, color_score, user_size, product)
            session = TryOnSession(
                user_id=current_user.id,
                product_id=product.id,
                mode=mode,
                user_photo_path=photo_path,
                fit_score=fit_score,
                color_match_score=color_score,
                overall_match_score=overall,
                size_recommendation=size_recommendation,
                notes="\n".join(recommendations),
            )
            db.session.add(session)
            db.session.commit()
            return jsonify({
                "session_id": session.id,
                "mode": mode,
                "fit_score": fit_score,
                "color_match_score": color_score,
                "overall_match_score": overall,
                "size_recommendation": size_recommendation,
                "recommendations": recommendations,
                "matched_products": [],
                "product": {
                    "id": product.id,
                    "name": product.name,
                    "category": product.category,
                    "price": product.price,
                    "primary_image": next((image.path for image in product.images if image.is_primary), None),
                },
            })

        photo_path = save_upload(request.files.get("clothing_photo"))
        clothing_data = analyze_clothing_photo(photo_path)
        products = Product.query.filter_by(is_active=True).all()
        ranked = find_similar_products(clothing_data, products)
        matched_ids = [str(product.id) for product, _score in ranked]
        matched = [
            {
                "id": product.id,
                "name": product.name,
                "category": product.category,
                "price": product.price,
                "primary_image": next((image.path for image in product.images if image.is_primary), None),
                "score": round(score, 1),
            }
            for product, score in ranked
        ]
        session = TryOnSession(
            user_id=current_user.id,
            mode=mode,
            clothing_photo_path=photo_path,
            fit_score=0.0,
            color_match_score=round(sum(min(100.0, score) for _product, score in ranked[:1]) / max(1, len(ranked[:1])), 1) if ranked else 0.0,
            overall_match_score=round(sum(item["score"] for item in matched) / max(1, len(matched)), 1),
            matched_product_ids=",".join(matched_ids),
            notes=f"Estimated clothing type: {clothing_data['estimated_type']}",
        )
        db.session.add(session)
        db.session.commit()
        return jsonify({
            "session_id": session.id,
            "mode": mode,
            "fit_score": session.fit_score,
            "color_match_score": session.color_match_score,
            "overall_match_score": session.overall_match_score,
            "size_recommendation": None,
            "recommendations": [f"Estimated clothing type: {clothing_data['estimated_type']}"],
            "matched_products": matched,
            "product": None,
        })
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except Exception:
        current_app.logger.exception("Try-on analysis failed")
        return jsonify({"error": "Could not analyze this image. Please try another photo."}), 500


@tryon.route("/result/<int:session_id>")
@login_required
def result(session_id):
    session = db.session.get(TryOnSession, session_id)
    if session is None or session.user_id != current_user.id:
        return render_template("errors/404.html"), 404
    product = db.session.get(Product, session.product_id) if session.product_id else None
    similar = []
    if product:
        similar = Product.query.filter(
            Product.is_active.is_(True),
            Product.id != product.id,
            Product.category == product.category,
        ).limit(4).all()
    return render_template("tryon/result.html", session=session, product=product, similar=similar)


@tryon.route("/save-to-wardrobe", methods=["POST"])
@login_required
def save_to_wardrobe():
    data = request.get_json(silent=True) or {}
    session_id = data.get("session_id")
    product_id = data.get("product_id")
    if not session_id or not product_id:
        return jsonify({"error": "session_id and product_id are required"}), 400
    session = db.session.get(TryOnSession, int(session_id))
    product = db.session.get(Product, int(product_id))
    if session is None or session.user_id != current_user.id:
        return jsonify({"error": "Session not found"}), 404
    if product is None:
        return jsonify({"error": "Product not found"}), 404
    existing = WardrobeItem.query.filter_by(user_id=current_user.id, product_id=product.id).first()
    if existing:
        return jsonify({"success": True, "already_saved": True})
    item = WardrobeItem(
        user_id=current_user.id,
        product_id=product.id,
        try_on_session_id=session.id,
        fit_score=session.fit_score,
        color_match_score=session.color_match_score,
        overall_match_score=session.overall_match_score,
    )
    db.session.add(item)
    db.session.commit()
    return jsonify({"success": True})


@tryon.route("/history")
@login_required
def history():
    sessions = TryOnSession.query.filter_by(user_id=current_user.id).order_by(TryOnSession.created_at.desc()).all()
    session_cards = [
        {"session": session, "product": db.session.get(Product, session.product_id) if session.product_id else None}
        for session in sessions
    ]
    return render_template("tryon/history.html", session_cards=session_cards)


@tryon.route("/upload/<path:filename>")
@login_required
def private_upload(filename):
    filename = Path(filename).name
    folder = Path(current_app.config["UPLOAD_FOLDER"]) / "tryon"
    for session in TryOnSession.query.filter_by(user_id=current_user.id).all():
        for stored_path in (session.user_photo_path, session.clothing_photo_path):
            if stored_path and Path(stored_path).name == filename:
                return send_from_directory(folder, filename, as_attachment=False)
    abort(404)
