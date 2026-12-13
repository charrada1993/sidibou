from extensions import db
from models.base import utcnow


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(80), unique=True, nullable=False, index=True)
    name_fr = db.Column(db.String(120), nullable=False)
    name_en = db.Column(db.String(120), nullable=False)
    name_ar = db.Column(db.String(120), nullable=False)
    description_fr = db.Column(db.String(255), default="")
    description_en = db.Column(db.String(255), default="")
    description_ar = db.Column(db.String(255), default="")
    image = db.Column(db.String(255), default="")
    display_order = db.Column(db.Integer, nullable=False, default=0, index=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    dishes = db.relationship("Dish", back_populates="category", lazy="dynamic")

    def localized_name(self, lang: str = "fr") -> str:
        return getattr(self, f"name_{lang}", None) or self.name_fr

    def localized_description(self, lang: str = "fr") -> str:
        return getattr(self, f"description_{lang}", None) or self.description_fr or ""

    def to_dict(self, lang: str = "fr", include_translations: bool = False) -> dict:
        data = {
            "id": self.id,
            "slug": self.slug,
            "name": self.localized_name(lang),
            "description": self.localized_description(lang),
            "image": self.image,
            "display_order": self.display_order,
            "is_active": self.is_active,
            "dish_count": self.dishes.filter_by(is_hidden=False).count(),
        }
        if include_translations:
            data.update({
                "name_fr": self.name_fr,
                "name_en": self.name_en,
                "name_ar": self.name_ar,
                "description_fr": self.description_fr,
                "description_en": self.description_en,
                "description_ar": self.description_ar,
            })
        return data
