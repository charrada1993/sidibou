from flask import Blueprint, jsonify, redirect, render_template, request, session, url_for
from extensions import db, limiter
from models.base import utcnow
from models.settings import ActivityLog, RestaurantSettings
from models.user import User
from services.security import get_csrf_token, require_csrf

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/admin/login", methods=["GET"])
def login_page():
    if session.get("admin_user_id"):
        return redirect(url_for("admin.dashboard_page"))
    settings = RestaurantSettings.query.first()
    return render_template(
        "admin/login.html",
        csrf_token=get_csrf_token(),
        settings=settings,
    )


@auth_bp.route("/api/admin/login", methods=["POST"])
@limiter.limit("10 per minute")
def api_login():
    data = request.get_json(silent=True) or request.form or {}
    username = str(data.get("username") or "").strip()
    password = str(data.get("password") or "")
    if not username or not password:
        return jsonify({"ok": False, "error": "Username and password are required"}), 400

    user = User.query.filter(
        ((User.username == username) | (User.email == username)),
        User.is_active.is_(True),
    ).first()

    if not user or not user.check_password(password):
        return jsonify({"ok": False, "error": "Invalid credentials"}), 401

    session.clear()
    session["admin_user_id"] = user.id
    session["admin_username"] = user.username
    csrf = get_csrf_token()

    user.last_login_at = utcnow()
    db.session.add(ActivityLog(user_id=user.id, username=user.username, action="login", details="Admin signed in"))
    db.session.commit()

    return jsonify({"ok": True, "data": {"user": user.to_dict(), "csrf_token": csrf}})


@auth_bp.route("/api/admin/logout", methods=["POST"])
@require_csrf
def api_logout():
    uid = session.get("admin_user_id")
    uname = session.get("admin_username", "admin")
    if uid:
        db.session.add(ActivityLog(user_id=uid, username=uname, action="logout", details="Admin signed out"))
        db.session.commit()
    session.clear()
    return jsonify({"ok": True, "data": {"logged_out": True}})
