from flask import Blueprint, jsonify, render_template, request
from flask_login import current_user, login_required
from sqlalchemy import or_

from extensions import csrf, db
from models import Product, ProductColor, ProductSize, WishlistItem


products = Blueprint("products", __name__)


def product_card_data(product):
    primary = next((image for image in product.images if image.is_primary), None)
    if primary is None:
        primary = product.images[0] if product.images else None
    return {
        "id": product.id,
        "name": product.name,
        "category": product.category,
        "gender": product.gender,
        "price": product.price,
        "fabric": product.fabric,
        "tags": product.tags,
        "primary_image": primary.path if primary else None,
        "colors": [{"name": color.color_name, "hex": color.hex_code} for color in product.colors],
        "available_sizes": [
            {"label": size.size_label, "stock_qty": size.stock_qty}
            for size in product.sizes
        ],
    }


@products.route("/")
def index():
    featured = Product.query.filter_by(is_active=True).filter(
        Product.sizes.any(ProductSize.stock_qty > 0)
    ).limit(6).all()
    return render_template("index.html", featured_products=featured)


@products.route("/shop")
def shop():
    colors = sorted(
        {(color.color_name, color.hex_code) for color in ProductColor.query.all()},
        key=lambda item: item[0],
    )
    return render_template("shop.html", available_colors=[{"name": name, "hex": hex_code} for name, hex_code in colors])


@products.route("/product/<int:product_id>")
def product_detail(product_id):
    product = db.session.get(Product, product_id)
    if product is None or not product.is_active:
        return render_template("errors/404.html"), 404
    related = Product.query.filter(
        Product.is_active.is_(True),
        Product.category == product.category,
        Product.id != product.id,
    ).limit(4).all()
    return render_template("product_detail.html", product=product, related=related)


@products.route("/api/products/search")
def product_search():
    query = Product.query.filter_by(is_active=True)

    text = request.args.get("q", "").strip()
    if text:
        pattern = f"%{text}%"
        query = query.filter(or_(Product.name.ilike(pattern), Product.description.ilike(pattern), Product.tags.ilike(pattern)))

    category = request.args.get("category", "").strip()
    if category and category.lower() != "all":
        category_lower = category.lower()
        if category_lower in {"men", "women"}:
            query = query.filter(Product.gender.ilike(category_lower))
        elif category_lower == "traditional":
            query = query.filter(or_(Product.category.ilike("%traditional%"), Product.tags.ilike("%traditional%")))
        elif category_lower in {"casual", "formal"}:
            query = query.filter(or_(Product.tags.ilike(f"%{category_lower}%"), Product.occasion_tags.ilike(f"%{category_lower}%"), Product.style.ilike(f"%{category_lower}%")))

    gender = request.args.get("gender", "").strip()
    if gender and gender.lower() != "all":
        query = query.filter(Product.gender.ilike(gender))

    color = request.args.get("color", "").strip()
    if color:
        from models import ProductColor
        query = query.filter(Product.colors.any(ProductColor.color_name.ilike(color)))

    size = request.args.get("size", "").strip()
    if size:
        query = query.filter(Product.sizes.any(
            (ProductSize.size_label.ilike(size)) & (ProductSize.stock_qty > 0)
        ))

    min_price = request.args.get("min_price", type=float)
    max_price = request.args.get("max_price", type=float)
    if min_price is not None:
        query = query.filter(Product.price >= min_price)
    if max_price is not None:
        query = query.filter(Product.price <= max_price)

    occasion = request.args.get("occasion", "").strip()
    if occasion:
        query = query.filter(Product.occasion_tags.ilike(f"%{occasion}%"))

    query = query.filter(Product.sizes.any(ProductSize.stock_qty > 0))

    sort = request.args.get("sort", "newest")
    if sort == "price_asc":
        query = query.order_by(Product.price.asc())
    elif sort == "price_desc":
        query = query.order_by(Product.price.desc())
    else:
        query = query.order_by(Product.id.desc())

    page = max(request.args.get("page", 1, type=int), 1)
    per_page = max(min(request.args.get("per_page", 12, type=int), 50), 1)
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    return jsonify({
        "products": [product_card_data(product) for product in pagination.items],
        "total": pagination.total,
        "page": pagination.page,
        "pages": pagination.pages,
    })


@products.route("/api/wishlist/add", methods=["POST"])
@csrf.exempt
def wishlist_add():
    if not current_user.is_authenticated:
        return jsonify({"error": "Login required"}), 401
    product_id = request.get_json(silent=True).get("product_id") if request.is_json else request.form.get("product_id")
    try:
        product_id = int(product_id)
    except (TypeError, ValueError):
        return jsonify({"error": "Valid product_id is required"}), 400
    if db.session.get(Product, product_id) is None:
        return jsonify({"error": "Product not found"}), 404
    existing = WishlistItem.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    if existing:
        return jsonify({"success": True, "already_saved": True})
    db.session.add(WishlistItem(user_id=current_user.id, product_id=product_id))
    db.session.commit()
    return jsonify({"success": True})


@products.route("/api/wishlist/remove", methods=["POST"])
@csrf.exempt
def wishlist_remove():
    if not current_user.is_authenticated:
        return jsonify({"error": "Login required"}), 401
    product_id = request.get_json(silent=True).get("product_id") if request.is_json else request.form.get("product_id")
    try:
        product_id = int(product_id)
    except (TypeError, ValueError):
        return jsonify({"error": "Valid product_id is required"}), 400
    item = WishlistItem.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    if item:
        db.session.delete(item)
        db.session.commit()
    return jsonify({"success": True})


@products.route("/wishlist")
@login_required
def wishlist():
    items = WishlistItem.query.filter_by(user_id=current_user.id).order_by(WishlistItem.created_at.desc()).all()
    wishlist_products = [db.session.get(Product, item.product_id) for item in items]
    return render_template("wishlist.html", wishlist_products=[product for product in wishlist_products if product])
