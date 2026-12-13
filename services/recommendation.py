from datetime import datetime
from models.dish import Dish


def _time_of_day_bucket(hour: int | None = None) -> str:
    h = hour if hour is not None else datetime.now().hour
    if 6 <= h < 12:
        return "morning"
    if 12 <= h < 16:
        return "lunch"
    if 16 <= h < 19:
        return "afternoon"
    return "dinner"


def build_recommendations(
    dishes: list[Dish],
    lang: str = "fr",
    diet: str = "",
    favorite_ids: set[int] | None = None,
    current_dish_id: int | None = None,
    hour: int | None = None,
) -> dict:
    """
    Transparent rule-based recommendation engine.
    Never fabricates customer history — only uses active filters, current dish,
    session favorites, popularity, time of day, and special offers.
    """
    favorite_ids = favorite_ids or set()
    available = [d for d in dishes if d.is_available and not d.is_hidden]

    # Respect selected dietary filter strictly
    if diet:
        diet_flags = [x.strip() for x in diet.split(",") if x.strip()]
        filtered = []
        for d in available:
            ok = True
            for flag in diet_flags:
                if flag in ("gluten_free", "dairy_free") and not d.allergens_verified:
                    ok = False
                elif flag == "vegetarian" and not d.is_vegetarian:
                    ok = False
                elif flag == "vegan" and not d.is_vegan:
                    ok = False
                elif flag == "gluten_free" and not d.is_gluten_free:
                    ok = False
                elif flag == "dairy_free" and not d.is_dairy_free:
                    ok = False
                elif flag == "spicy" and not d.is_spicy:
                    ok = False
                elif flag == "seafood" and not d.is_seafood:
                    ok = False
                elif flag == "popular" and not d.is_popular:
                    ok = False
            if ok:
                filtered.append(d)
        available = filtered

    if current_dish_id:
        available = [d for d in available if d.id != current_dish_id]

    bucket = _time_of_day_bucket(hour)

    # 1. Popular today (real popular flag + view_count)
    popular = sorted(
        available,
        key=lambda d: (1 if d.is_popular else 0, d.view_count, 1 if d.is_featured else 0),
        reverse=True,
    )[:4]

    # 2. Time-based & offer picks
    if bucket == "morning":
        preferred_slugs = {"boissons-chaudes", "boissons-fraiches", "desserts", "entrees"}
        reason_key = "time_morning"
    elif bucket == "lunch":
        preferred_slugs = {"salades", "specialites-tunisiennes", "grillades", "fruits-de-mer"}
        reason_key = "time_lunch"
    elif bucket == "afternoon":
        preferred_slugs = {"desserts", "boissons-chaudes", "boissons-fraiches"}
        reason_key = "time_afternoon"
    else:
        preferred_slugs = {"fruits-de-mer", "specialites-tunisiennes", "grillades", "pates"}
        reason_key = "time_dinner"

    # Boost favorite categories
    fav_cat_ids = {d.category_id for d in dishes if d.id in favorite_ids}
    scored = []
    for d in available:
        if d.id in favorite_ids:
            continue
        score = 0
        if d.is_special_offer:
            score += 4
        if d.category and d.category.slug in preferred_slugs:
            score += 3
        if d.category_id in fav_cat_ids:
            score += 3
        if d.is_featured:
            score += 2
        if d.is_popular:
            score += 1
        scored.append((score, d.view_count, d))

    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    for_you = [item[2] for item in scored[:4]]

    # 3. Tunisian specialties
    tunisian = [
        d for d in available
        if d.category and d.category.slug == "specialites-tunisiennes"
    ][:4]

    # 4. Complete your meal with a dessert or drink
    desserts = [
        d for d in available
        if d.category and d.category.slug in ("desserts", "boissons-chaudes", "boissons-fraiches")
    ][:4]

    # 5. Special offers
    offers = [d for d in available if d.is_special_offer][:4]

    return {
        "time_bucket": bucket,
        "reason_key": reason_key,
        "based_on_favorites": bool(fav_cat_ids),
        "sections": {
            "for_you": [d.to_dict(lang) for d in for_you],
            "popular": [d.to_dict(lang) for d in popular],
            "tunisian": [d.to_dict(lang) for d in tunisian],
            "desserts": [d.to_dict(lang) for d in desserts],
            "offers": [d.to_dict(lang) for d in offers],
        },
    }
