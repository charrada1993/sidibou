import secrets
from flask import Blueprint, Response, current_app, jsonify, render_template, request, session
from extensions import db
from models.settings import ActivityLog, RestaurantSettings
from models.table import Table
from services.qr_generator import generate_qr_png_bytes
from services.security import admin_login_required, require_csrf

qr_bp = Blueprint("qr", __name__)


def _public_base_url() -> str:
    configured = current_app.config.get("PUBLIC_BASE_URL")
    if configured:
        return configured.rstrip("/")
    return request.url_root.rstrip("/")


def _new_table_code(name: str) -> str:
    prefix = "".join(ch for ch in name.upper() if ch.isalnum())[:4] or "TBL"
    for _ in range(10):
        code = f"{prefix}-{secrets.token_hex(2).upper()}"
        if not Table.query.filter_by(code=code).first():
            return code
    return secrets.token_hex(4).upper()


@qr_bp.route("/api/admin/qr/tables", methods=["GET"])
@admin_login_required
def list_tables():
    base = _public_base_url()
    tables = Table.query.order_by(Table.id.asc()).all()
    return jsonify({"ok": True, "data": [t.to_dict(base) for t in tables]})


@qr_bp.route("/api/admin/qr/tables", methods=["POST"])
@admin_login_required
@require_csrf
def create_table():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name") or "").strip()[:60]
    if not name:
        return jsonify({"ok": False, "error": "Table name is required"}), 400
    seats = data.get("seats", 4)
    try:
        seats = max(1, min(int(seats), 30))
    except (ValueError, TypeError):
        seats = 4
    zone = str(data.get("zone") or "Salle").strip()[:60]
    code = _new_table_code(name)

    table = Table(name=name, code=code, seats=seats, zone=zone, is_active=bool(data.get("is_active", True)))
    db.session.add(table)
    db.session.add(ActivityLog(
        user_id=session.get("admin_user_id"),
        username=session.get("admin_username", "admin"),
        action="table_create",
        details=f"Created table {name} ({code})",
    ))
    db.session.commit()
    return jsonify({"ok": True, "data": table.to_dict(_public_base_url())}), 201


@qr_bp.route("/api/admin/qr/tables/<int:table_id>", methods=["PUT"])
@admin_login_required
@require_csrf
def update_table(table_id: int):
    table = db.session.get(Table, table_id)
    if not table:
        return jsonify({"ok": False, "error": "Table not found"}), 404
    data = request.get_json(silent=True) or {}
    if "name" in data:
        name = str(data["name"]).strip()[:60]
        if not name:
            return jsonify({"ok": False, "error": "Table name cannot be empty"}), 400
        table.name = name
    if "seats" in data:
        try:
            table.seats = max(1, min(int(data["seats"]), 30))
        except (ValueError, TypeError):
            pass
    if "zone" in data:
        table.zone = str(data["zone"]).strip()[:60]
    if "is_active" in data:
        table.is_active = bool(data["is_active"])
    db.session.commit()
    return jsonify({"ok": True, "data": table.to_dict(_public_base_url())})


@qr_bp.route("/api/admin/qr/tables/<int:table_id>", methods=["DELETE"])
@admin_login_required
@require_csrf
def delete_table(table_id: int):
    table = db.session.get(Table, table_id)
    if not table:
        return jsonify({"ok": False, "error": "Table not found"}), 404
    db.session.delete(table)
    db.session.commit()
    return jsonify({"ok": True, "data": {"deleted": table_id}})


@qr_bp.route("/api/admin/qr/tables/<int:table_id>/image", methods=["GET"])
@admin_login_required
def table_qr_image(table_id: int):
    table = db.session.get(Table, table_id)
    if not table:
        return jsonify({"ok": False, "error": "Table not found"}), 404
    url = f"{_public_base_url()}/q/{table.code}"
    png_bytes = generate_qr_png_bytes(url)
    download = request.args.get("download") == "1"
    headers = {}
    if download:
        headers["Content-Disposition"] = f'attachment; filename="qr-{table.code.lower()}.png"'
    return Response(png_bytes, mimetype="image/png", headers=headers)


@qr_bp.route("/admin/tables/<int:table_id>/print", methods=["GET"])
@admin_login_required
def print_table_label(table_id: int):
    table = db.session.get(Table, table_id)
    if not table:
        return "Table not found", 404
    settings = RestaurantSettings.query.first()
    return render_template(
        "admin/print_qr.html",
        table=table.to_dict(_public_base_url()),
        settings=settings,
    )
