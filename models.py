import uuid
from datetime import datetime, timezone

from flask_login import UserMixin
from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from extensions import db


class User(UserMixin, db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_admin: Mapped[bool] = mapped_column(default=False, nullable=False)
    participant_code: Mapped[str] = mapped_column(String(36), unique=True, default=lambda: str(uuid.uuid4()), nullable=False)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc), nullable=False)

    def __repr__(self):
        return f"<User {self.email}>"


class Product(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(String(1000), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    gender: Mapped[str] = mapped_column(String(20), nullable=False)
    price: Mapped[float] = mapped_column(nullable=False)
    fabric: Mapped[str] = mapped_column(String(100), nullable=False)
    material_composition: Mapped[str] = mapped_column(String(200), nullable=False)
    texture: Mapped[str] = mapped_column(String(100), nullable=False)
    stretch: Mapped[str] = mapped_column(String(50), nullable=False)
    transparency: Mapped[str] = mapped_column(String(50), nullable=False)
    care_instructions: Mapped[str] = mapped_column(String(300), nullable=False)
    tags: Mapped[str] = mapped_column(String(300), nullable=False)
    style: Mapped[str] = mapped_column(String(100), nullable=False)
    fit_type: Mapped[str] = mapped_column(String(100), nullable=False)
    occasion_tags: Mapped[str] = mapped_column(String(300), nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)

    images: Mapped[list["ProductImage"]] = relationship(back_populates="product", cascade="all, delete-orphan")
    colors: Mapped[list["ProductColor"]] = relationship(back_populates="product", cascade="all, delete-orphan")
    sizes: Mapped[list["ProductSize"]] = relationship(back_populates="product", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Product {self.name}>"


class ProductImage(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"), nullable=False)
    path: Mapped[str] = mapped_column(String(255), nullable=False)
    is_primary: Mapped[bool] = mapped_column(default=True, nullable=False)
    product: Mapped["Product"] = relationship(back_populates="images")

    def __repr__(self):
        return f"<ProductImage {self.path}>"


class ProductColor(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"), nullable=False)
    color_name: Mapped[str] = mapped_column(String(50), nullable=False)
    hex_code: Mapped[str] = mapped_column(String(7), nullable=False)
    product: Mapped["Product"] = relationship(back_populates="colors")

    def __repr__(self):
        return f"<ProductColor {self.color_name}>"


class ProductSize(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"), nullable=False)
    size_label: Mapped[str] = mapped_column(String(10), nullable=False)
    chest_cm: Mapped[float] = mapped_column(nullable=False)
    waist_cm: Mapped[float] = mapped_column(nullable=False)
    hip_cm: Mapped[float] = mapped_column(nullable=False)
    shoulder_cm: Mapped[float] = mapped_column(nullable=False)
    length_cm: Mapped[float] = mapped_column(nullable=False)
    sleeve_cm: Mapped[float | None] = mapped_column(nullable=True)
    stock_qty: Mapped[int] = mapped_column(default=0, nullable=False)
    product: Mapped["Product"] = relationship(back_populates="sizes")

    def __repr__(self):
        return f"<ProductSize {self.size_label}>"


class WishlistItem(db.Model):
    __table_args__ = (
        UniqueConstraint("user_id", "product_id", name="uq_wishlist_user_product"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc), nullable=False)

    def __repr__(self):
        return f"<WishlistItem user={self.user_id} product={self.product_id}>"


class TryOnSession(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=False)
    product_id: Mapped[int | None] = mapped_column(ForeignKey("product.id"), nullable=True)
    mode: Mapped[str] = mapped_column(String(20), nullable=False)
    user_photo_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    clothing_photo_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    fit_score: Mapped[float | None] = mapped_column(nullable=True)
    color_match_score: Mapped[float | None] = mapped_column(nullable=True)
    overall_match_score: Mapped[float | None] = mapped_column(nullable=True)
    size_recommendation: Mapped[str | None] = mapped_column(String(50), nullable=True)
    matched_product_ids: Mapped[str | None] = mapped_column(db.Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(db.Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc), nullable=False)

    def __repr__(self):
        return f"<TryOnSession {self.id} {self.mode}>"


class WardrobeItem(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"), nullable=False)
    try_on_session_id: Mapped[int | None] = mapped_column(ForeignKey("try_on_session.id"), nullable=True)
    fit_score: Mapped[float | None] = mapped_column(nullable=True)
    color_match_score: Mapped[float | None] = mapped_column(nullable=True)
    overall_match_score: Mapped[float | None] = mapped_column(nullable=True)
    saved_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc), nullable=False)

    def __repr__(self):
        return f"<WardrobeItem {self.id}>"


class Review(db.Model):
    __table_args__ = (UniqueConstraint("user_id", "product_id", name="uq_review_user_product"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"), nullable=False)
    rating: Mapped[int] = mapped_column(nullable=False)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    body: Mapped[str] = mapped_column(db.Text, nullable=False)
    verified_purchase: Mapped[bool] = mapped_column(default=False, nullable=False)
    helpful_count: Mapped[int] = mapped_column(default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)


class Cart(db.Model):
    __table_args__ = (UniqueConstraint("user_id", "product_id", "color", "size", name="uq_cart_variant"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"), nullable=False)
    color: Mapped[str] = mapped_column(String(50), nullable=False)
    size: Mapped[str] = mapped_column(String(10), nullable=False)
    quantity: Mapped[int] = mapped_column(default=1, nullable=False)
    added_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc), nullable=False)


class Order(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    total_amount: Mapped[float] = mapped_column(nullable=False)
    shipping_name: Mapped[str] = mapped_column(String(100), nullable=False)
    shipping_address: Mapped[str] = mapped_column(db.Text, nullable=False)
    shipping_city: Mapped[str] = mapped_column(String(100), nullable=False)
    shipping_state: Mapped[str] = mapped_column(String(100), nullable=False)
    shipping_pincode: Mapped[str] = mapped_column(String(20), nullable=False)
    shipping_phone: Mapped[str] = mapped_column(String(30), nullable=False)
    payment_method: Mapped[str] = mapped_column(String(20), nullable=False)
    payment_status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    notes: Mapped[str | None] = mapped_column(db.Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)


class OrderItem(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("order.id"), nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"), nullable=False)
    color: Mapped[str] = mapped_column(String(50), nullable=False)
    size: Mapped[str] = mapped_column(String(10), nullable=False)
    quantity: Mapped[int] = mapped_column(nullable=False)
    unit_price: Mapped[float] = mapped_column(nullable=False)
    total_price: Mapped[float] = mapped_column(nullable=False)
