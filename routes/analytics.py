from flask import Blueprint, jsonify, request
from services.analytics import get_dashboard_summary, get_full_analytics
from services.security import admin_login_required

analytics_bp = Blueprint("analytics", __name__)


@analytics_bp.route("/api/admin/dashboard")
@admin_login_required
def admin_dashboard_api():
    return jsonify({"ok": True, "data": get_dashboard_summary()})


@analytics_bp.route("/api/admin/analytics")
@admin_login_required
def admin_analytics_api():
    raw_days = request.args.get("days", "30")
    days = int(raw_days) if raw_days.isdigit() else 30
    return jsonify({"ok": True, "data": get_full_analytics(days=days)})
