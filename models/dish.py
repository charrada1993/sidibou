from decimal import Decimal
from extensions import db
from models.base import utcnow


class Ingredient(db.Model):
    __tablename__ = "ingredients"

    id = db.Column(db.Integer, primary_key=True)
    name_fr = db.Column(db.String(100), nullable=False, unique=True)
    name_en = db.Column(db.String(100), default="")
    name_ar = db.Column(db.String(100), default="")


class Allergen(db.Model):
    __tablename__ = "allergens"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    name_fr = db.Column(db.String(80), nullable=False)
    name_en = db.Column(db.String(80), nullable=False)
    name_ar = db.Column(db.String(80), nullable=False)

    def to_dict(self, lang: str = "fr") -> dict:
        return {
            "id": self.id,
            "code": self.code,
            "name": getattr(self, f"name_{lang}", None) or self.name_fr,
        }


class DishAllergen(db.Model):
    __tablename__ = "dish_allergens"

    dish_id = db.Column(db.Integer, db.ForeignKey("dishes.id", ondelete="CASCADE"), primary_key=True)
    allergen_id = db.Column(db.Integer, db.ForeignKey("allergens.id", ondelete="CASCADE"), primary_key=True)
    note = db.Column(db.String(160), default="")

    allergen = db.relationship("Allergen")


class DishTranslation(db.Model):
    __tablename__ = "dish_translations"
    __table_args__ = (
        db.UniqueConstraint("dish_id", "lang", name="uq_dish_translation_lang"),
    )

    id = db.Column(db.Integer, primary_key=True)
    dish_id = db.Column(db.Integer, db.ForeignKey("dishes.id", ondelete="CASCADE"), nullable=False, index=True)
    lang = db.Column(db.String(8), nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False)
    short_description = db.Column(db.String(260), default="")
    description = db.Column(db.Text, default="")
    ingredients_text = db.Column(db.Text, default="")


class Dish(db.Model):
    __tablename__ = "dishes"

    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False, index=True)
    short_description = db.Column(db.String(260), default="")
    description = db.Column(db.Text, default="")
    ingredients_text = db.Column(db.Text, default="")
    price = db.Column(db.Numeric(10, 2), nullable=False)
    image = db.Column(db.String(255), default="")
    image_is_illustrative = db.Column(db.Boolean, nullable=False, default=True)
    preparation_time = db.Column(db.Integer, nullable=True)  # minutes

    # Availability & merchandising
    is_available = db.Column(db.Boolean, nullable=False, default=True, index=True)
    is_hidden = db.Column(db.Boolean, nullable=False, default=False, index=True)
    is_featured = db.Column(db.Boolean, nullable=False, default=False, index=True)
    is_popular = db.Column(db.Boolean, nullable=False, default=False, index=True)
    is_special_offer = db.Column(db.Boolean, nullable=False, default=False, index=True)
    is_demo = db.Column(db.Boolean, nullable=False, default=False)
    available_from = db.Column(db.String(5), nullable=True)  # "HH:MM" optional
    available_until = db.Column(db.String(5), nullable=True)  # "HH:MM" optional

    # Dietary & safety metadata
    allergens_verified = db.Column(db.Boolean, nullable=False, default=False)
    is_vegetarian = db.Column(db.Boolean, nullable=False, default=False)
    is_vegan = db.Column(db.Boolean, nullable=False, default=False)
    is_gluten_free = db.Column(db.Boolean, nullable=False, default=False)
    is_dairy_free = db.Column(db.Boolean, nullable=False, default=False)
    is_spicy = db.Column(db.Boolean, nullable=False, default=False)
    is_seafood = db.Column(db.Boolean, nullable=False, default=False)

    # Options (JSON string: list of {"label": str, "extra_price": "0.00"})
    options_json = db.Column(db.Text, default="[]")

    # Badge & analytics
    badge_key = db.Column(db.String(40), default="")  # e.g. "signature", "new", "daily_special"
    view_count = db.Column(db.Integer, nullable=False, default=0)

    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    category = db.relationship("Category", back_populates="dishes")
    translations = db.relationship("DishTranslation", cascade="all, delete-orphan", lazy="joined")
    allergen_links = db.relationship("DishAllergen", cascade="all, delete-orphan", lazy="joined")

    def get_translation(self, lang: str = "fr") -> dict:
        tr_map = {t.lang: t for t in self.translations}
        tr = tr_map.get(lang) or tr_map.get("fr")
        if tr:
            return {
                "name": tr.name,
                "short_description": tr.short_description or self.short_description or "",
                "description": tr.description or self.description or "",
                "ingredients_text": tr.ingredients_text or self.ingredients_text or "",
            }
        return {
            "name": self.name,
            "short_description": self.short_description or "",
            "description": self.description or "",
            "ingredients_text": self.ingredients_text or "",
        }

    def is_currently_available(self) -> bool:
        """Check both manual availability flag and optional HH:MM daily schedule."""
        if not self.is_available or self.is_hidden:
            return False
        if not self.available_from and not self.available_until:
            return True
        from datetime import datetime
        now_hhmm = datetime.now().strftime("%H:%M")
        start = (self.available_from or "00:00")[:5]
        end = (self.available_until or "23:59")[:5]
        if start <= end:
            return start <= now_hhmm <= end
        # Overnight window (e.g. 18:00 - 02:00)
        return now_hhmm >= start or now_hhmm <= end

    def decimal_price(self) -> Decimal:
        return Decimal(str(self.price)).quantize(Decimal("0.01"))

    def to_dict(self, lang: str = "fr", include_all_translations: bool = False) -> dict:
        import json

        tr = self.get_translation(lang)
        try:
            options = json.loads(self.options_json or "[]")
            if not isinstance(options, list):
                options = []
        except (ValueError, TypeError):
            options = []

        data = {
            "id": self.id,
            "category_id": self.category_id,
            "category_slug": self.category.slug if self.category else "",
            "category_name": self.category.localized_name(lang) if self.category else "",
            "name": tr["name"],
            "short_description": tr["short_description"],
            "description": tr["description"],
            "ingredients_text": tr["ingredients_text"],
            "price": f"{self.decimal_price():.2f}",
            "price_num": float(self.decimal_price()),
            "image": self.image,
            "image_is_illustrative": self.image_is_illustrative,
            "preparation_time": self.preparation_time,
            "is_available": self.is_currently_available(),
            "manual_available": self.is_available,
            "is_hidden": self.is_hidden,
            "is_featured": self.is_featured,
            "is_popular": self.is_popular,
            "is_special_offer": self.is_special_offer,
            "is_demo": self.is_demo,
            "available_from": self.available_from or "",
            "available_until": self.available_until or "",
            "allergens_verified": self.allergens_verified,
            "allergens": [
                {
                    "code": link.allergen.code,
                    "name": getattr(link.allergen, f"name_{lang}", None) or link.allergen.name_fr,
                    "note": link.note or "",
                }
                for link in self.allergen_links
                if link.allergen
            ],
            "dietary": {
                "vegetarian": self.is_vegetarian,
                "vegan": self.is_vegan,
                "gluten_free": self.is_gluten_free,
                "dairy_free": self.is_dairy_free,
                "spicy": self.is_spicy,
                "seafood": self.is_seafood,
            },
            "options": options,
            "badge_key": self.badge_key or "",
            "view_count": self.view_count,
        }
        if include_all_translations:
            data["translations"] = {
                t.lang: {
                    "name": t.name,
                    "short_description": t.short_description or "",
                    "description": t.description or "",
                    "ingredients_text": t.ingredients_text or "",
                }
                for t in self.translations
            }
            data["allergen_codes"] = [link.allergen.code for link in self.allergen_links if link.allergen]
        return data
