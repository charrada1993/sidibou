import json
import re
from decimal import Decimal, InvalidOperation
from flask import Blueprint, jsonify, render_template, request, session
from extensions import db
from models.category import Category
from models.dish import Allergen, Dish, DishAllergen, DishTranslation
from models.order import ORDER_STATUSES, Order
from models.settings import ActivityLog, RestaurantSettings
from services.security import admin_login_required, get_csrf_token, require_csrf, save_uploaded_image

admin_bp = Blueprint("admin", __name__)


def _log(action: str, details: str) -> None:
    db.session.add(ActivityLog(
        user_id=session.get("admin_user_id"),
        username=session.get("admin_username", "admin"),
        action=action,
        details=details[:255],
    ))


def _slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower().strip()).strip("-")
    return s or "category"


def _admin_ctx(active_page: str) -> dict:
    settings = RestaurantSettings.query.first()
    return {
        "active_page": active_page,
        "csrf_token": get_csrf_token(),
        "admin_username": session.get("admin_username", "admin"),
        "settings": settings,
    }


# ---------- Admin HTML Pages ----------

@admin_bp.route("/admin")
@admin_bp.route("/admin/dashboard")
@admin_login_required
def dashboard_page():
    return render_template("admin/dashboard.html", **_admin_ctx("dashboard"))


@admin_bp.route("/admin/dishes")
@admin_login_required
def dishes_page():
    cats = Category.query.order_by(Category.display_order.asc()).all()
    allergens = Allergen.query.order_by(Allergen.id.asc()).all()
    return render_template(
        "admin/dishes.html",
        categories=[c.to_dict("fr", include_translations=True) for c in cats],
        allergens=[a.to_dict("fr") for a in allergens],
        **_admin_ctx("dishes"),
    )


@admin_bp.route("/admin/categories")
@admin_login_required
def categories_page():
    return render_template("admin/categories.html", **_admin_ctx("categories"))


@admin_bp.route("/admin/orders")
@admin_login_required
def orders_page():
    return render_template("admin/orders.html", statuses=ORDER_STATUSES, **_admin_ctx("orders"))


@admin_bp.route("/admin/tables")
@admin_login_required
def tables_page():
    return render_template("admin/tables.html", **_admin_ctx("tables"))


@admin_bp.route("/admin/analytics")
@admin_login_required
def analytics_page():
    return render_template("admin/analytics.html", **_admin_ctx("analytics"))


@admin_bp.route("/admin/settings")
@admin_login_required
def settings_page():
    return render_template("admin/settings.html", **_admin_ctx("settings"))


# ---------- Admin Upload API ----------

@admin_bp.route("/api/admin/upload", methods=["POST"])
@admin_login_required
@require_csrf
def upload_image():
    file_obj = request.files.get("file") or request.files.get("image")
    ok, result = save_uploaded_image(file_obj)
    if not ok:
        return jsonify({"ok": False, "error": result}), 400
    _log("image_upload", f"Uploaded image {result}")
    db.session.commit()
    return jsonify({"ok": True, "data": {"url": result}}), 201


# ---------- Admin Dishes CRUD ----------

def _parse_price(raw) -> Decimal | None:
    try:
        val = Decimal(str(raw)).quantize(Decimal("0.01"))
        if val < 0 or val > Decimal("9999.99"):
            return None
        return val
    except (InvalidOperation, ValueError, TypeError):
        return None


def _sync_dish_translations(dish: Dish, tr_data: dict) -> None:
    if not isinstance(tr_data, dict):
        return
    existing = {t.lang: t for t in dish.translations}
    for lang in ("fr", "en", "ar"):
        entry = tr_data.get(lang)
        if not isinstance(entry, dict):
            continue
        name = str(entry.get("name") or "").strip()[:150]
        if not name:
            continue
        if lang in existing:
            t = existing[lang]
            t.name = name
            t.short_description = str(entry.get("short_description") or "").strip()[:260]
            t.description = str(entry.get("description") or "").strip()
            t.ingredients_text = str(entry.get("ingredients_text") or "").strip()
        else:
            db.session.add(DishTranslation(
                dish_id=dish.id,
                lang=lang,
                name=name,
                short_description=str(entry.get("short_description") or "").strip()[:260],
                description=str(entry.get("description") or "").strip(),
                ingredients_text=str(entry.get("ingredients_text") or "").strip(),
            ))


def _sync_dish_allergens(dish: Dish, codes: list) -> None:
    if not isinstance(codes, list):
        return
    DishAllergen.query.filter_by(dish_id=dish.id).delete()
    clean_codes = {str(c).strip().lower() for c in codes if c}
    if not clean_codes:
        return
    allergens = Allergen.query.filter(Allergen.code.in_(clean_codes)).all()
    for a in allergens:
        db.session.add(DishAllergen(dish_id=dish.id, allergen_id=a.id))


@admin_bp.route("/api/admin/dishes", methods=["GET"])
@admin_login_required
def admin_list_dishes():
    dishes = Dish.query.order_by(Dish.category_id.asc(), Dish.id.desc()).all()
    return jsonify({"ok": True, "data": [d.to_dict("fr", include_all_translations=True) for d in dishes]})


@admin_bp.route("/api/admin/dishes", methods=["POST"])
@admin_login_required
@require_csrf
def admin_create_dish():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name") or "").strip()[:150]
    price = _parse_price(data.get("price"))
    cat_id = data.get("category_id")
    if not name or price is None or not isinstance(cat_id, int):
        return jsonify({"ok": False, "error": "name, valid price, and integer category_id are required"}), 400
    if not db.session.get(Category, cat_id):
        return jsonify({"ok": False, "error": "Category not found"}), 404

    options = data.get("options", [])
    if not isinstance(options, list):
        options = []

    dish = Dish(
        category_id=cat_id,
        name=name,
        short_description=str(data.get("short_description") or "").strip()[:260],
        description=str(data.get("description") or "").strip(),
        ingredients_text=str(data.get("ingredients_text") or "").strip(),
        price=price,
        image=str(data.get("image") or "").strip()[:255],
        image_is_illustrative=bool(data.get("image_is_illustrative", False)),
        preparation_time=int(data["preparation_time"]) if str(data.get("preparation_time", "")).isdigit() else None,
        is_available=bool(data.get("is_available", True)),
        is_hidden=bool(data.get("is_hidden", False)),
        is_featured=bool(data.get("is_featured", False)),
        is_popular=bool(data.get("is_popular", False)),
        is_special_offer=bool(data.get("is_special_offer", False)),
        is_demo=bool(data.get("is_demo", False)),
        available_from=str(data.get("available_from") or "").strip()[:5] or None,
        available_until=str(data.get("available_until") or "").strip()[:5] or None,
        allergens_verified=bool(data.get("allergens_verified", False)),
        is_vegetarian=bool(data.get("is_vegetarian", False)),
        is_vegan=bool(data.get("is_vegan", False)),
        is_gluten_free=bool(data.get("is_gluten_free", False)),
        is_dairy_free=bool(data.get("is_dairy_free", False)),
        is_spicy=bool(data.get("is_spicy", False)),
        is_seafood=bool(data.get("is_seafood", False)),
        badge_key=str(data.get("badge_key") or "").strip()[:40],
        options_json=json.dumps(options, ensure_ascii=False),
    )
    db.session.add(dish)
    db.session.flush()
    _sync_dish_translations(dish, data.get("translations") or {})
    if "allergen_codes" in data:
        _sync_dish_allergens(dish, data.get("allergen_codes") or [])
    _log("dish_create", f"Created dish '{dish.name}' ({dish.price} TND)")
    db.session.commit()
    return jsonify({"ok": True, "data": dish.to_dict("fr", include_all_translations=True)}), 201


@admin_bp.route("/api/admin/dishes/<int:dish_id>", methods=["PUT"])
@admin_login_required
@require_csrf
def admin_update_dish(dish_id: int):
    dish = db.session.get(Dish, dish_id)
    if not dish:
        return jsonify({"ok": False, "error": "Dish not found"}), 404
    data = request.get_json(silent=True) or {}

    if "name" in data:
        name = str(data["name"]).strip()[:150]
        if not name:
            return jsonify({"ok": False, "error": "Dish name cannot be empty"}), 400
        dish.name = name
    if "price" in data:
        price = _parse_price(data["price"])
        if price is None:
            return jsonify({"ok": False, "error": "Invalid price"}), 400
        dish.price = price
    if "category_id" in data and isinstance(data["category_id"], int):
        if not db.session.get(Category, data["category_id"]):
            return jsonify({"ok": False, "error": "Category not found"}), 404
        dish.category_id = data["category_id"]

    for field in ("short_description", "description", "ingredients_text", "image", "badge_key"):
        if field in data:
            setattr(dish, field, str(data[field] or "").strip())

    if "preparation_time" in data:
        raw_pt = str(data["preparation_time"] or "").strip()
        dish.preparation_time = int(raw_pt) if raw_pt.isdigit() else None

    for bfield in (
        "is_available", "is_hidden", "is_featured", "is_popular", "is_special_offer",
        "is_demo", "image_is_illustrative", "allergens_verified",
        "is_vegetarian", "is_vegan", "is_gluten_free", "is_dairy_free", "is_spicy", "is_seafood",
    ):
        if bfield in data:
            setattr(dish, bfield, bool(data[bfield]))

    if "available_from" in data:
        dish.available_from = str(data["available_from"] or "").strip()[:5] or None
    if "available_until" in data:
        dish.available_until = str(data["available_until"] or "").strip()[:5] or None
    if "options" in data and isinstance(data["options"], list):
        dish.options_json = json.dumps(data["options"], ensure_ascii=False)
    if "translations" in data:
        _sync_dish_translations(dish, data["translations"])
    if "allergen_codes" in data:
        _sync_dish_allergens(dish, data["allergen_codes"])

    _log("dish_update", f"Updated dish #{dish.id} '{dish.name}'")
    db.session.commit()
    return jsonify({"ok": True, "data": dish.to_dict("fr", include_all_translations=True)})


@admin_bp.route("/api/admin/dishes/<int:dish_id>", methods=["DELETE"])
@admin_login_required
@require_csrf
def admin_delete_dish(dish_id: int):
    dish = db.session.get(Dish, dish_id)
    if not dish:
        return jsonify({"ok": False, "error": "Dish not found"}), 404
    name = dish.name
    db.session.delete(dish)
    _log("dish_delete", f"Deleted dish '{name}'")
    db.session.commit()
    return jsonify({"ok": True, "data": {"deleted": dish_id}})


# ---------- Admin Categories CRUD ----------

@admin_bp.route("/api/admin/categories", methods=["GET"])
@admin_login_required
def admin_list_categories():
    cats = Category.query.order_by(Category.display_order.asc(), Category.id.asc()).all()
    return jsonify({"ok": True, "data": [c.to_dict("fr", include_translations=True) for c in cats]})


@admin_bp.route("/api/admin/categories", methods=["POST"])
@admin_login_required
@require_csrf
def admin_create_category():
    data = request.get_json(silent=True) or {}
    name_fr = str(data.get("name_fr") or data.get("name") or "").strip()[:120]
    if not name_fr:
        return jsonify({"ok": False, "error": "name_fr is required"}), 400
    slug = _slugify(str(data.get("slug") or name_fr))
    if Category.query.filter_by(slug=slug).first():
        slug = f"{slug}-{Category.query.count() + 1}"

    cat = Category(
        slug=slug,
        name_fr=name_fr,
        name_en=str(data.get("name_en") or name_fr).strip()[:120],
        name_ar=str(data.get("name_ar") or name_fr).strip()[:120],
        description_fr=str(data.get("description_fr") or "").strip()[:255],
        description_en=str(data.get("description_en") or "").strip()[:255],
        description_ar=str(data.get("description_ar") or "").strip()[:255],
        image=str(data.get("image") or "").strip()[:255],
        display_order=int(data.get("display_order") or 0),
        is_active=bool(data.get("is_active", True)),
    )
    db.session.add(cat)
    _log("category_create", f"Created category '{cat.name_fr}'")
    db.session.commit()
    return jsonify({"ok": True, "data": cat.to_dict("fr", include_translations=True)}), 201


@admin_bp.route("/api/admin/categories/<int:cat_id>", methods=["PUT"])
@admin_login_required
@require_csrf
def admin_update_category(cat_id: int):
    cat = db.session.get(Category, cat_id)
    if not cat:
        return jsonify({"ok": False, "error": "Category not found"}), 404
    data = request.get_json(silent=True) or {}
    for field in ("name_fr", "name_en", "name_ar", "description_fr", "description_en", "description_ar", "image"):
        if field in data:
            val = str(data[field] or "").strip()
            if field == "name_fr" and not val:
                return jsonify({"ok": False, "error": "name_fr cannot be empty"}), 400
            setattr(cat, field, val)
    if "display_order" in data:
        try:
            cat.display_order = int(data["display_order"])
        except (ValueError, TypeError):
            pass
    if "is_active" in data:
        cat.is_active = bool(data["is_active"])
    _log("category_update", f"Updated category '{cat.name_fr}'")
    db.session.commit()
    return jsonify({"ok": True, "data": cat.to_dict("fr", include_translations=True)})


@admin_bp.route("/api/admin/categories/<int:cat_id>", methods=["DELETE"])
@admin_login_required
@require_csrf
def admin_delete_category(cat_id: int):
    cat = db.session.get(Category, cat_id)
    if not cat:
        return jsonify({"ok": False, "error": "Category not found"}), 404
    if cat.dishes.count() > 0:
        return jsonify({"ok": False, "error": "Cannot delete category that still contains dishes"}), 409
    name = cat.name_fr
    db.session.delete(cat)
    _log("category_delete", f"Deleted category '{name}'")
    db.session.commit()
    return jsonify({"ok": True, "data": {"deleted": cat_id}})


# ---------- Admin Orders ----------

@admin_bp.route("/api/admin/orders", methods=["GET"])
@admin_login_required
def admin_list_orders():
    status = request.args.get("status", "").strip().lower()
    query = Order.query.order_by(Order.created_at.desc())
    if status in ORDER_STATUSES:
        query = query.filter_by(status=status)
    return jsonify({"ok": True, "data": [o.to_dict() for o in query.limit(100).all()]})


@admin_bp.route("/api/admin/orders/<int:order_id>/status", methods=["PUT"])
@admin_login_required
@require_csrf
def admin_update_order_status(order_id: int):
    order = db.session.get(Order, order_id)
    if not order:
        return jsonify({"ok": False, "error": "Order not found"}), 404
    data = request.get_json(silent=True) or {}
    new_status = str(data.get("status") or "").strip().lower()
    if new_status not in ORDER_STATUSES:
        return jsonify({"ok": False, "error": f"Invalid status. Allowed: {', '.join(ORDER_STATUSES)}"}), 400
    old_status = order.status
    order.status = new_status
    _log("order_status", f"Order {order.order_number}: {old_status} -> {new_status}")
    db.session.commit()
    return jsonify({"ok": True, "data": order.to_dict()})


# ---------- Admin Settings & Activity ----------

@admin_bp.route("/api/admin/settings", methods=["GET"])
@admin_login_required
def admin_get_settings():
    settings = RestaurantSettings.query.first()
    if not settings:
        settings = RestaurantSettings()
        db.session.add(settings)
        db.session.commit()
    return jsonify({"ok": True, "data": settings.to_admin_dict()})


@admin_bp.route("/api/admin/settings", methods=["PUT"])
@admin_login_required
@require_csrf
def admin_update_settings():
    settings = RestaurantSettings.query.first()
    if not settings:
        settings = RestaurantSettings()
        db.session.add(settings)
    data = request.get_json(silent=True) or {}
    for field in (
        "name", "tagline_fr", "tagline_en", "tagline_ar",
        "description_fr", "description_en", "description_ar",
        "logo_url", "hero_image_url", "address", "phone", "whatsapp",
        "email", "instagram_url", "opening_hours", "currency", "default_language",
    ):
        if field in data:
            setattr(settings, field, str(data[field] or "").strip())
    if "supported_languages" in data:
        val = data["supported_languages"]
        if isinstance(val, list):
            settings.supported_languages = ",".join(str(x).strip()[:2] for x in val if x)
        else:
            settings.supported_languages = str(val).strip()
    if "ordering_enabled" in data:
        settings.ordering_enabled = bool(data["ordering_enabled"])
    if "demo_notice_enabled" in data:
        settings.demo_notice_enabled = bool(data["demo_notice_enabled"])
    _log("settings_update", "Updated restaurant settings")
    db.session.commit()
    return jsonify({"ok": True, "data": settings.to_admin_dict()})


@admin_bp.route("/api/admin/activity", methods=["GET"])
@admin_login_required
def admin_activity():
    logs = ActivityLog.query.order_by(ActivityLog.created_at.desc()).limit(25).all()
    return jsonify({"ok": True, "data": [l.to_dict() for l in logs]})
