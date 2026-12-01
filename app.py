import click
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from flask import Flask, jsonify, render_template, request
from sqlalchemy import text
from werkzeug.security import generate_password_hash

from extensions import csrf, db, login_manager, migrate
from models import Product, ProductColor, ProductImage, ProductSize, User
from routes.api import api
from routes.auth import auth
from routes.products import products
from routes.tryon import tryon
from routes.assistant import assistant
from routes.wardrobe import wardrobe
from routes.cart import cart
from routes.orders import orders
from routes.reviews import reviews
from routes.admin import admin


def create_app():
    app = Flask(__name__)
    app.config.from_object("config")
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    migrate.init_app(app, db)
    login_manager.login_view = "auth.login"

    app.register_blueprint(api, url_prefix="/api")
    app.register_blueprint(auth, url_prefix="/auth")
    app.register_blueprint(products)
    app.register_blueprint(tryon)
    app.register_blueprint(assistant)
    app.register_blueprint(wardrobe)
    app.register_blueprint(cart)
    app.register_blueprint(orders)
    app.register_blueprint(reviews)
    app.register_blueprint(admin)

    @app.after_request
    def add_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; frame-ancestors 'self'"
        if app.config["ENVIRONMENT"] == "production" and request.is_secure:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response

    @app.errorhandler(413)
    def file_too_large(_error):
        return jsonify({"error": "File too large (max 5 MB)"}), 413

    @app.errorhandler(400)
    def bad_request(_error):
        return render_template("errors/400.html"), 400

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(_error):
        app.logger.exception("Unhandled application error")
        return render_template("errors/500.html"), 500

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("errors/403.html"), 403

    with app.app_context():
        db.create_all()

    @app.cli.command("create-admin")
    @click.option("--name", prompt=True)
    @click.option("--email", prompt=True)
    @click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
    def create_admin(name, email, password):
        """Create an administrator account."""
        email = email.strip().lower()
        if User.query.filter_by(email=email).first():
            click.echo("An account with that email already exists.")
            return
        if len(password) < 8:
            click.echo("Password must be at least 8 characters.")
            return
        admin = User(
            name=name.strip(),
            email=email,
            password_hash=generate_password_hash(password),
            is_admin=True,
        )
        db.session.add(admin)
        db.session.commit()
        click.echo(f"Admin account created: {email}")

    @app.cli.command("seed")
    def seed():
        """Seed realistic catalog data once."""
        if Product.query.first():
            click.echo("Products already exist; seed skipped.")
            return

        catalog = [
            ("Men's Classic Oxford Shirt", "shirts", "men", "classic"),
            ("Men's Linen Blend Shirt", "shirts", "men", "smart casual"),
            ("Men's Slim Fit Cotton Shirt", "shirts", "men", "office"),
            ("Men's Essential T-Shirt", "t-shirts", "men", "casual"),
            ("Men's Printed Crew T-Shirt", "t-shirts", "men", "casual"),
            ("Men's Polo T-Shirt", "t-shirts", "men", "smart casual"),
            ("Men's Chino Trousers", "trousers", "men", "office"),
            ("Men's Tailored Trousers", "trousers", "men", "formal"),
            ("Men's Straight Leg Jeans", "jeans", "men", "casual"),
            ("Men's Slim Jeans", "jeans", "men", "casual"),
            ("Men's Denim Jacket", "jackets", "men", "casual"),
            ("Men's Cotton Jacket", "jackets", "men", "casual"),
            ("Women's Cotton Shirt", "shirts", "women", "casual"),
            ("Women's Satin Shirt", "shirts", "women", "party"),
            ("Women's Relaxed T-Shirt", "t-shirts", "women", "casual"),
            ("Women's Printed T-Shirt", "t-shirts", "women", "casual"),
            ("Women's Palazzo Trousers", "trousers", "women", "casual"),
            ("Women's Tailored Trousers", "trousers", "women", "office"),
            ("Women's Straight Jeans", "jeans", "women", "casual"),
            ("Women's A-Line Dress", "dresses", "women", "casual"),
            ("Women's Midi Dress", "dresses", "women", "party"),
            ("Women's Denim Jacket", "jackets", "women", "casual"),
            ("Unisex Cotton Kurta", "traditional wear", "unisex", "wedding"),
            ("Women's Printed Saree", "traditional wear", "women", "wedding"),
            ("Men's Festive Kurta", "traditional wear", "men", "wedding"),
        ]
        color_sets = [
            ("Navy", "#1F3557"), ("White", "#FFFFFF"), ("Black", "#202020"),
            ("Beige", "#C6B79A"), ("Green", "#5C7461"), ("Pink", "#D99AA8"),
        ]
        size_specs = [
            ("S", 86, 72, 88, 40, 68),
            ("M", 92, 78, 94, 42, 70),
            ("L", 98, 84, 100, 44, 72),
            ("XL", 104, 90, 106, 46, 74),
            ("XXL", 110, 96, 112, 48, 76),
        ]

        for index, (name, category, gender, style) in enumerate(catalog, start=1):
            product = Product(
                name=name,
                description=f"A comfortable {style} {category} made for everyday wear.",
                category=category,
                gender=gender,
                price=float(799 + (index % 12) * 250),
                fabric="Cotton blend",
                material_composition="60% cotton, 40% polyester",
                texture="Smooth",
                stretch="Moderate",
                transparency="Opaque",
                care_instructions="Machine wash cold; tumble dry low.",
                tags=f"{category},{style},everyday",
                style=style,
                fit_type="regular" if index % 3 else "slim",
                occasion_tags="Casual,Office",
                is_active=True,
            )
            db.session.add(product)
            db.session.flush()

            db.session.add(ProductImage(
                product_id=product.id,
                path=f"img/products/placeholder-{product.id}.png",
                is_primary=True,
            ))
            selected_colors = color_sets[(index - 1) % len(color_sets):(index - 1) % len(color_sets) + 3]
            if len(selected_colors) < 2:
                selected_colors = (color_sets[-1], color_sets[0])
            for color_name, hex_code in selected_colors:
                db.session.add(ProductColor(product_id=product.id, color_name=color_name, hex_code=hex_code))

            for size_index, (label, chest, waist, hip, shoulder, length) in enumerate(size_specs):
                stock = 0 if (index + size_index) % 9 == 0 else 4 + ((index * 3 + size_index) % 12)
                db.session.add(ProductSize(
                    product_id=product.id,
                    size_label=label,
                    chest_cm=float(chest),
                    waist_cm=float(waist),
                    hip_cm=float(hip),
                    shoulder_cm=float(shoulder),
                    length_cm=float(length),
                    sleeve_cm=float(length + 4) if category not in ("dresses", "trousers", "jeans") else None,
                    stock_qty=stock,
                ))

        db.session.commit()
        product_count = len(catalog)
        color_count = sum(len(color_sets[(i - 1) % len(color_sets):(i - 1) % len(color_sets) + 3]) if len(color_sets[(i - 1) % len(color_sets):(i - 1) % len(color_sets) + 3]) >= 2 else 2 for i in range(1, product_count + 1))
        size_count = product_count * len(size_specs)
        click.echo(f"Seed complete: {product_count} products, {color_count} colors, {size_count} sizes.")

    @app.cli.command("generate-placeholders")
    def generate_placeholders():
        """Generate temporary product image placeholders."""
        output_dir = Path(app.config["BASE_DIR"]) / "static" / "img" / "products"
        output_dir.mkdir(parents=True, exist_ok=True)
        generated = 0

        for product in Product.query.filter_by(is_active=True).all():
            color = product.colors[0].hex_code if product.colors else "#1F3557"
            image = Image.new("RGB", (800, 900), color=color)
            draw = ImageDraw.Draw(image)
            try:
                font = ImageFont.truetype("arial.ttf", 48)
            except OSError:
                font = ImageFont.load_default()

            words = product.name.split()
            lines = []
            current = ""
            for word in words:
                candidate = f"{current} {word}".strip()
                if draw.textbbox((0, 0), candidate, font=font)[2] > 620:
                    lines.append(current)
                    current = word
                else:
                    current = candidate
            if current:
                lines.append(current)

            start_y = (900 - 60 * len(lines)) // 2
            for index, line in enumerate(lines):
                box = draw.textbbox((0, 0), line, font=font)
                draw.text(((800 - (box[2] - box[0])) // 2, start_y + index * 60), line, fill="white", font=font)

            relative_path = f"img/products/{product.id}_primary.png"
            image.save(output_dir / f"{product.id}_primary.png")
            primary = next((row for row in product.images if row.is_primary), None)
            if primary:
                primary.path = relative_path
            else:
                db.session.add(ProductImage(product_id=product.id, path=relative_path, is_primary=True))
            generated += 1

        db.session.commit()
        click.echo(f"Generated {generated} placeholder images.")

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(debug=application.config["DEBUG"])
