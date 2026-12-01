import json

from flask import Blueprint, current_app, jsonify
from sqlalchemy import text

from config import PRODUCTS_FILE
from extensions import db


api = Blueprint("api", __name__)


@api.get("/health")
def health():
    try:
        db.session.execute(text("SELECT 1"))
    except Exception:
        current_app.logger.exception("Database health check failed")
        return jsonify({"status": "error", "message": "Database unavailable"}), 503
    return jsonify({"status": "ok", "message": "Virtual Try-On API is running"})


@api.get("/products")
def products():
    try:
        with PRODUCTS_FILE.open(encoding="utf-8") as products_file:
            products_data = json.load(products_file)
        if not isinstance(products_data, list):
            raise ValueError("Product data must be a JSON list")
    except (OSError, json.JSONDecodeError, ValueError) as error:
        current_app.logger.error("Unable to load products: %s", error)
        return jsonify({"error": f"Unable to load products: {error}"}), 500

    return jsonify(products_data)


@api.post("/tryon")
def tryon():
    return jsonify({"error": "Try-on not implemented yet"}), 501
