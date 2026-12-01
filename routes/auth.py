import re

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db
from models import User


auth = Blueprint("auth", __name__)
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@auth.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("auth.profile"))

    values = {"name": "", "email": ""}
    if request.method == "POST":
        values["name"] = request.form.get("name", "").strip()
        values["email"] = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        consent = request.form.get("research_consent")
        errors = []

        if not values["name"]:
            errors.append("Name is required.")
        if not EMAIL_PATTERN.match(values["email"]):
            errors.append("Enter a valid email address.")
        if len(password) < 8:
            errors.append("Password must be at least 8 characters.")
        if password != confirm_password:
            errors.append("Passwords do not match.")
        if not consent:
            errors.append("Research participation consent is required.")
        if not errors and User.query.filter_by(email=values["email"].lower()).first():
            errors.append("An account with that email already exists.")

        if not errors:
            user = User(
                name=values["name"],
                email=values["email"].lower(),
                password_hash=generate_password_hash(password),
                participant_code=secrets_token(),
            )
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("Registration successful.")
            return redirect(url_for("auth.profile"))

        for error in errors:
            flash(error)

    return render_template("auth/register.html", values=values)


def secrets_token():
    import uuid
    return str(uuid.uuid4())


@auth.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("auth.profile"))

    email = ""
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email.lower()).first()
        if user is None or not check_password_hash(user.password_hash, password):
            flash("Invalid email or password.")
        else:
            login_user(user)
            return redirect(request.args.get("next") or url_for("auth.profile"))

    return render_template("auth/login.html", email=email)


@auth.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.")
    return redirect(url_for("auth.login"))


@auth.route("/profile")
@login_required
def profile():
    return render_template("auth/profile.html", user=current_user)
