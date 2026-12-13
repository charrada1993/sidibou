from datetime import datetime, timedelta, timezone
from decimal import Decimal
from sqlalchemy import func
from extensions import db
from models.category import Category
from models.dish import Dish
from models.order import Order, OrderItem
from models.table import QRScan, Table


def get_dashboard_summary() -> dict:
    total_dishes = Dish.query.count()
    available_dishes = Dish.query.filter_by(is_available=True, is_hidden=False).count()
    unavailable_dishes = Dish.query.filter(
        (Dish.is_available.is_(False)) | (Dish.is_hidden.is_(True))
    ).count()
    total_orders = Order.query.count()
    pending_orders = Order.query.filter_by(status="pending").count()
    completed_orders = Order.query.filter_by(status="completed").count()
    total_qr_scans = QRScan.query.count()
    total_tables = Table.query.count()

    revenue_row = (
        db.session.query(func.coalesce(func.sum(Order.total), 0))
        .filter(Order.status != "cancelled")
        .scalar()
    )
    total_revenue = Decimal(str(revenue_row or 0)).quantize(Decimal("0.01"))

    popular_dishes = (
        Dish.query.order_by(Dish.view_count.desc(), Dish.is_popular.desc())
        .limit(5)
        .all()
    )

    recent_orders = (
        Order.query.order_by(Order.created_at.desc())
        .limit(6)
        .all()
    )

    return {
        "kpis": {
            "total_dishes": total_dishes,
            "available_dishes": available_dishes,
            "unavailable_dishes": unavailable_dishes,
            "total_orders": total_orders,
            "pending_orders": pending_orders,
            "completed_orders": completed_orders,
            "total_qr_scans": total_qr_scans,
            "total_tables": total_tables,
            "total_revenue": f"{total_revenue:.2f}",
        },
        "popular_dishes": [
            {
                "id": d.id,
                "name": d.name,
                "view_count": d.view_count,
                "price": f"{d.decimal_price():.2f}",
                "is_available": d.is_available,
            }
            for d in popular_dishes
        ],
        "recent_orders": [o.to_dict() for o in recent_orders],
    }


def get_full_analytics(days: int = 30) -> dict:
    days = max(7, min(days, 90))
    now = datetime.now(timezone.utc)
    start_date = (now - timedelta(days=days - 1)).date()

    # Daily order volume (real DB records)
    orders = Order.query.filter(Order.created_at >= datetime.combine(start_date, datetime.min.time(), tzinfo=timezone.utc)).all()
    scans = QRScan.query.filter(QRScan.scanned_at >= datetime.combine(start_date, datetime.min.time(), tzinfo=timezone.utc)).all()

    daily_map: dict[str, dict] = {}
    for i in range(days):
        day = (start_date + timedelta(days=i)).isoformat()
        daily_map[day] = {"date": day, "orders": 0, "revenue": 0.0, "scans": 0}

    for o in orders:
        if o.created_at:
            key = o.created_at.date().isoformat()
            if key in daily_map:
                daily_map[key]["orders"] += 1
                if o.status != "cancelled":
                    daily_map[key]["revenue"] = round(daily_map[key]["revenue"] + float(o.total), 2)

    for s in scans:
        if s.scanned_at:
            key = s.scanned_at.date().isoformat()
            if key in daily_map:
                daily_map[key]["scans"] += 1

    # Most ordered dishes (real OrderItem aggregation)
    top_ordered_rows = (
        db.session.query(
            OrderItem.dish_name,
            func.sum(OrderItem.quantity).label("qty"),
            func.sum(OrderItem.line_total).label("revenue"),
        )
        .join(Order, OrderItem.order_id == Order.id)
        .filter(Order.status != "cancelled")
        .group_by(OrderItem.dish_name)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(8)
        .all()
    )

    # Most viewed dishes
    most_viewed = (
        Dish.query.order_by(Dish.view_count.desc())
        .limit(8)
        .all()
    )

    # Popular categories (by views + dish count)
    categories = Category.query.order_by(Category.display_order.asc()).all()
    category_stats = []
    for c in categories:
        c_dishes = c.dishes.all()
        views = sum(d.view_count for d in c_dishes)
        category_stats.append({
            "id": c.id,
            "name": c.name_fr,
            "dish_count": len(c_dishes),
            "views": views,
        })
    category_stats.sort(key=lambda x: x["views"], reverse=True)

    # Period totals
    week_start = now - timedelta(days=7)
    weekly_orders = sum(1 for o in orders if o.created_at and (o.created_at if o.created_at.tzinfo else o.created_at.replace(tzinfo=timezone.utc)) >= week_start)
    weekly_scans = sum(1 for s in scans if s.scanned_at and (s.scanned_at if s.scanned_at.tzinfo else s.scanned_at.replace(tzinfo=timezone.utc)) >= week_start)
    today_key = now.date().isoformat()
    today_orders = daily_map.get(today_key, {}).get("orders", 0)

    return {
        "range_days": days,
        "totals": {
            "today_orders": today_orders,
            "weekly_orders": weekly_orders,
            "monthly_orders": len(orders),
            "weekly_scans": weekly_scans,
            "total_qr_scans": QRScan.query.count(),
            "total_orders": Order.query.count(),
        },
        "daily": list(daily_map.values()),
        "top_ordered_dishes": [
            {"name": r.dish_name, "quantity": int(r.qty or 0), "revenue": round(float(r.revenue or 0), 2)}
            for r in top_ordered_rows
        ],
        "most_viewed_dishes": [
            {"id": d.id, "name": d.name, "views": d.view_count, "category": d.category.name_fr if d.category else ""}
            for d in most_viewed
        ],
        "popular_categories": category_stats,
    }
