from flask import Blueprint, Response, abort, redirect, render_template, request, session, url_for
from extensions import db
from models.category import Category
from models.dish import Allergen, Dish
from models.settings import RestaurantSettings
from models.table import QRScan, Table
from services.translation import load_translations, normalize_lang

main_bp = Blueprint("main", __name__)


def _get_settings() -> RestaurantSettings:
    settings = RestaurantSettings.query.first()
    if not settings:
        settings = RestaurantSettings()
        db.session.add(settings)
        db.session.commit()
    return settings


def _get_lang(settings: RestaurantSettings) -> str:
    q_lang = request.args.get("lang")
    if q_lang:
        lang = normalize_lang(q_lang, settings.default_language)
        session["lang"] = lang
        return lang
    return normalize_lang(session.get("lang"), settings.default_language)


def _get_active_table() -> Table | None:
    code = session.get("table_code")
    if not code:
        return None
    return Table.query.filter_by(code=code, is_active=True).first()


@main_bp.route("/")
def index():
    settings = _get_settings()
    lang = _get_lang(settings)
    t = load_translations(lang)
    featured = (
        Dish.query.filter_by(is_hidden=False, is_available=True, is_featured=True)
        .order_by(Dish.view_count.desc(), Dish.id.asc())
        .limit(6)
        .all()
    )
    offers = (
        Dish.query.filter_by(is_hidden=False, is_available=True, is_special_offer=True)
        .limit(3)
        .all()
    )
    categories = (
        Category.query.filter_by(is_active=True)
        .order_by(Category.display_order.asc())
        .all()
    )
    gallery = (
        Dish.query.filter(Dish.is_hidden.is_(False), Dish.image != "")
        .order_by(Dish.is_featured.desc(), Dish.id.asc())
        .limit(6)
        .all()
    )
    return render_template(
        "index.html",
        settings=settings,
        pub_settings=settings.to_public_dict(lang),
        lang=lang,
        dir="rtl" if lang == "ar" else "ltr",
        t=t,
        featured_dishes=[d.to_dict(lang) for d in featured],
        special_offers=[d.to_dict(lang) for d in offers],
        categories=[c.to_dict(lang) for c in categories],
        gallery_dishes=[d.to_dict(lang) for d in gallery],
        active_table=_get_active_table(),
    )


@main_bp.route("/menu")
def menu_page():
    settings = _get_settings()
    lang = _get_lang(settings)
    t = load_translations(lang)
    categories = (
        Category.query.filter_by(is_active=True)
        .order_by(Category.display_order.asc())
        .all()
    )
    allergens = Allergen.query.order_by(Allergen.id.asc()).all()
    return render_template(
        "menu.html",
        settings=settings,
        pub_settings=settings.to_public_dict(lang),
        lang=lang,
        dir="rtl" if lang == "ar" else "ltr",
        t=t,
        categories=[c.to_dict(lang) for c in categories],
        allergens=[a.to_dict(lang) for a in allergens],
        active_table=_get_active_table(),
    )


@main_bp.route("/dish/<int:dish_id>")
def dish_page(dish_id: int):
    settings = _get_settings()
    lang = _get_lang(settings)
    t = load_translations(lang)
    dish = db.session.get(Dish, dish_id)
    if not dish or dish.is_hidden:
        abort(404)
    dish.view_count = (dish.view_count or 0) + 1
    db.session.commit()
    related = (
        Dish.query.filter(
            Dish.category_id == dish.category_id,
            Dish.id != dish.id,
            Dish.is_hidden.is_(False),
            Dish.is_available.is_(True),
        )
        .limit(3)
        .all()
    )
    return render_template(
        "dish.html",
        settings=settings,
        pub_settings=settings.to_public_dict(lang),
        lang=lang,
        dir="rtl" if lang == "ar" else "ltr",
        t=t,
        dish=dish.to_dict(lang),
        related_dishes=[d.to_dict(lang) for d in related],
        active_table=_get_active_table(),
    )


@main_bp.route("/q/<code>")
def qr_entry(code: str):
    """Dynamic QR code entry point: records real scan and identifies table."""
    clean_code = code.strip().upper()[:32]
    table = Table.query.filter_by(code=clean_code, is_active=True).first()
    settings = _get_settings()
    lang = _get_lang(settings)
    if table:
        session["table_code"] = table.code
        session["table_name"] = table.name
        scan = QRScan(
            table_id=table.id,
            language=lang,
            user_agent=(request.user_agent.string or "")[:200],
        )
        db.session.add(scan)
        db.session.commit()
        return redirect(url_for("main.menu_page", table=table.code))
    return redirect(url_for("main.menu_page"))


@main_bp.route("/sitemap.xml")
def sitemap():
    base = request.url_root.rstrip("/")
    urls = [
        f"{base}/",
        f"{base}/menu",
    ]
    for dish in Dish.query.filter_by(is_hidden=False).all():
        urls.append(f"{base}/dish/{dish.id}")
    xml_items = "".join(f"<url><loc>{u}</loc></url>" for u in urls)
    xml = f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{xml_items}</urlset>'
    return Response(xml, mimetype="application/xml")


@main_bp.route("/robots.txt")
def robots():
    base = request.url_root.rstrip("/")
    content = f"User-agent: *\nAllow: /\nDisallow: /admin\nDisallow: /api/admin\nSitemap: {base}/sitemap.xml\n"
    return Response(content, mimetype="text/plain")
