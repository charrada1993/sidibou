import json
import secrets
from decimal import Decimal
from flask import Blueprint, jsonify, request, session
from extensions import db, limiter
from models.dish import Dish
from models.order import Order, OrderItem
from models.settings import RestaurantSettings
from models.table import Table

orders_api_bp = Blueprint("orders_api", __name__)


def _generate_order_number() -> str:
    return f"SBS-{secrets.token_hex(3).upper()}"


@orders_api_bp.route("/api/orders", methods=["POST"])
@limiter.limit("20 per minute")
def create_order():
    settings = RestaurantSettings.query.first()
    if settings and not settings.ordering_enabled:
        return jsonify({"ok": False, "error": "Ordering is currently disabled"}), 403

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"ok": False, "error": "Invalid JSON payload"}), 400

    items_raw = payload.get("items")
    if not isinstance(items_raw, list) or not items_raw:
        return jsonify({"ok": False, "error": "Order must contain at least one item"}), 400

    if len(items_raw) > 50:
        return jsonify({"ok": False, "error": "Too many items in a single order"}), 400

    customer_notes = str(payload.get("customer_notes") or "").strip()[:500]
    table_code = str(payload.get("table_code") or session.get("table_code") or "").strip().upper()[:32]
    table = Table.query.filter_by(code=table_code, is_active=True).first() if table_code else None

    order_items: list[OrderItem] = []
    subtotal = Decimal("0.00")

    for entry in items_raw:
        if not isinstance(entry, dict):
            return jsonify({"ok": False, "error": "Invalid item entry"}), 400
        dish_id = entry.get("dish_id")
        qty = entry.get("quantity")
        if not isinstance(dish_id, int) or isinstance(dish_id, bool):
            return jsonify({"ok": False, "error": "Invalid dish_id"}), 400
        if not isinstance(qty, int) or isinstance(qty, bool) or qty < 1 or qty > 50:
            return jsonify({"ok": False, "error": "Quantity must be an integer between 1 and 50"}), 400

        dish = db.session.get(Dish, dish_id)
        if not dish or not dish.is_currently_available():
            return jsonify({"ok": False, "error": f"Dish {dish_id} is unavailable"}), 400

        # IMPORTANT: Compute unit_price strictly from database Decimal price (never trust client price)
        unit_price = dish.decimal_price()
        selected_option = str(entry.get("selected_option") or "").strip()[:120]
        if selected_option:
            try:
                opts = json.loads(dish.options_json or "[]")
            except (ValueError, TypeError):
                opts = []
            for opt in opts:
                if isinstance(opt, dict) and str(opt.get("label", "")).strip() == selected_option:
                    try:
                        extra = Decimal(str(opt.get("extra_price", "0"))).quantize(Decimal("0.01"))
                        if extra > 0:
                            unit_price += extra
                    except Exception:
                        pass
                    break

        line_total = (unit_price * qty).quantize(Decimal("0.01"))
        subtotal += line_total
        notes = str(entry.get("notes") or "").strip()[:255]

        order_items.append(OrderItem(
            dish_id=dish.id,
            dish_name=dish.name,
            unit_price=unit_price,
            quantity=qty,
            line_total=line_total,
            selected_option=selected_option,
            notes=notes,
        ))

    order_number = _generate_order_number()
    while Order.query.filter_by(order_number=order_number).first():
        order_number = _generate_order_number()

    order = Order(
        order_number=order_number,
        table_id=table.id if table else None,
        status="pending",
        subtotal=subtotal,
        total=subtotal,
        currency=(settings.currency if settings else "TND"),
        customer_notes=customer_notes,
        items=order_items,
    )
    db.session.add(order)
    db.session.commit()

    return jsonify({"ok": True, "data": order.to_dict()}), 201


@orders_api_bp.route("/api/orders/<ref>")
def get_order(ref: str):
    if ref.isdigit():
        order = db.session.get(Order, int(ref))
    else:
        order = Order.query.filter_by(order_number=ref.strip().upper()).first()
    if not order:
        return jsonify({"ok": False, "error": "Order not found"}), 404
    return jsonify({"ok": True, "data": order.to_dict()})
