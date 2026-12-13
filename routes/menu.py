from flask import Blueprint, jsonify, request, session
from extensions import db
from models.category import Category
from models.dish import Allergen, Dish
from models.settings import RestaurantSettings
from services.recommendation import build_recommendations
from services.translation import load_translations, normalize_lang

menu_api_bp = Blueprint("menu_api", __name__)


def _settings() -> RestaurantSettings:
    s = RestaurantSettings.query.first()
    if not s:
        s = RestaurantSettings()
        db.session.add(s)
        db.session.commit()
    return s


def _lang(settings: RestaurantSettings) -> str:
    return normalize_lang(request.args.get("lang") or session.get("lang"), settings.default_language)


def _apply_dish_filters(dishes: list[Dish], q: str, category: str, diet: str, allergen_free: str, available_only: bool, sort: str) -> list[Dish]:
    items = [d for d in dishes if not d.is_hidden]
    if available_only:
        items = [d for d in items if d.is_available]

    if category and category != "all":
        items = [d for d in items if d.category and d.category.slug == category]

    if q:
        ql = q.strip().lower()
        matched = []
        for d in items:
            haystack = [
                d.name,
                d.short_description or "",
                d.description or "",
                d.ingredients_text or "",
                d.category.name_fr if d.category else "",
                d.category.name_en if d.category else "",
                d.category.name_ar if d.category else "",
            ]
            for tr in d.translations:
                haystack.extend([tr.name, tr.short_description or "", tr.description or "", tr.ingredients_text or ""])
            if any(ql in (h or "").lower() for h in haystack):
                matched.append(d)
        items = matched

    if diet:
        flags = [f.strip().lower() for f in diet.split(",") if f.strip()]
        filtered = []
        for d in items:
            ok = True
            for flag in flags:
                if flag == "vegetarian" and not d.is_vegetarian:
                    ok = False
                elif flag == "vegan" and not d.is_vegan:
                    ok = False
                elif flag == "gluten_free" and not (d.is_gluten_free and d.allergens_verified):
                    ok = False
                elif flag == "dairy_free" and not (d.is_dairy_free and d.allergens_verified):
                    ok = False
                elif flag == "spicy" and not d.is_spicy:
                    ok = False
                elif flag == "seafood" and not d.is_seafood:
                    ok = False
                elif flag == "popular" and not d.is_popular:
                    ok = False
                elif flag == "special" and not d.is_special_offer:
                    ok = False
            if ok:
                filtered.append(d)
        items = filtered

    if allergen_free:
        avoid_codes = {c.strip().lower() for c in allergen_free.split(",") if c.strip()}
        safe = []
        for d in items:
            # Never claim allergen-free if allergens are unverified
            if not d.allergens_verified:
                continue
            dish_codes = {link.allergen.code.lower() for link in d.allergen_links if link.allergen}
            if not (dish_codes & avoid_codes):
                safe.append(d)
        items = safe

    if sort == "price_asc":
        items.sort(key=lambda d: (d.decimal_price(), d.name.lower()))
    elif sort == "price_desc":
        items.sort(key=lambda d: (d.decimal_price(), d.name.lower()), reverse=True)
    elif sort == "alpha":
        items.sort(key=lambda d: d.name.lower())
    else:
        items.sort(key=lambda d: (1 if d.is_popular else 0, 1 if d.is_featured else 0, d.view_count), reverse=True)

    return items


@menu_api_bp.route("/api/settings")
def get_public_settings():
    settings = _settings()
    lang = _lang(settings)
    return jsonify({"ok": True, "data": settings.to_public_dict(lang)})


@menu_api_bp.route("/api/translations/<lang>")
def get_translations(lang: str):
    code = normalize_lang(lang)
    session["lang"] = code
    return jsonify({"ok": True, "lang": code, "dir": "rtl" if code == "ar" else "ltr", "data": load_translations(code)})


@menu_api_bp.route("/api/categories")
def get_categories():
    settings = _settings()
    lang = _lang(settings)
    cats = Category.query.filter_by(is_active=True).order_by(Category.display_order.asc()).all()
    return jsonify({"ok": True, "data": [c.to_dict(lang) for c in cats]})


@menu_api_bp.route("/api/dishes")
def get_dishes():
    settings = _settings()
    lang = _lang(settings)
    q = request.args.get("q", "")
    category = request.args.get("category", "")
    diet = request.args.get("diet", "")
    allergen_free = request.args.get("allergen_free", "")
    sort = request.args.get("sort", "popular")
    available_only = request.args.get("available_only", "0") == "1"

    all_dishes = Dish.query.join(Category).filter(Category.is_active.is_(True), Dish.is_hidden.is_(False)).all()
    filtered = _apply_dish_filters(all_dishes, q, category, diet, allergen_free, available_only, sort)

    unverified_excluded = 0
    if allergen_free or any(f in ("gluten_free", "dairy_free") for f in diet.split(",")):
        unverified_excluded = sum(1 for d in all_dishes if not d.allergens_verified)

    return jsonify({
        "ok": True,
        "count": len(filtered),
        "unverified_excluded": unverified_excluded,
        "data": [d.to_dict(lang) for d in filtered],
    })


@menu_api_bp.route("/api/dishes/<int:dish_id>")
def get_dish_detail(dish_id: int):
    settings = _settings()
    lang = _lang(settings)
    dish = db.session.get(Dish, dish_id)
    if not dish or dish.is_hidden:
        return jsonify({"ok": False, "error": "Dish not found"}), 404
    if request.args.get("track") == "1":
        dish.view_count = (dish.view_count or 0) + 1
        db.session.commit()
    return jsonify({"ok": True, "data": dish.to_dict(lang)})


@menu_api_bp.route("/api/menu")
def get_full_menu():
    settings = _settings()
    lang = _lang(settings)
    cats = Category.query.filter_by(is_active=True).order_by(Category.display_order.asc()).all()
    dishes = (
        Dish.query.join(Category)
        .filter(Category.is_active.is_(True), Dish.is_hidden.is_(False))
        .order_by(Category.display_order.asc(), Dish.is_popular.desc(), Dish.id.asc())
        .all()
    )
    allergens = Allergen.query.order_by(Allergen.id.asc()).all()
    return jsonify({
        "ok": True,
        "lang": lang,
        "data": {
            "settings": settings.to_public_dict(lang),
            "categories": [c.to_dict(lang) for c in cats],
            "dishes": [d.to_dict(lang) for d in dishes],
            "allergens": [a.to_dict(lang) for a in allergens],
        },
    })


@menu_api_bp.route("/api/recommendations")
def get_recommendations():
    settings = _settings()
    lang = _lang(settings)
    diet = request.args.get("diet", "")
    fav_raw = request.args.get("favorites", "")
    fav_ids = {int(x) for x in fav_raw.split(",") if x.strip().isdigit()}
    dish_id_raw = request.args.get("dish_id", "")
    dish_id = int(dish_id_raw) if dish_id_raw.isdigit() else None

    dishes = Dish.query.join(Category).filter(Category.is_active.is_(True), Dish.is_hidden.is_(False)).all()
    result = build_recommendations(dishes, lang=lang, diet=diet, favorite_ids=fav_ids, current_dish_id=dish_id)
    return jsonify({"ok": True, "data": result})
