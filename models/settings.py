from extensions import db
from models.base import utcnow


class RestaurantSettings(db.Model):
    __tablename__ = "restaurant_settings"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, default="Sidi Bousaid Resto-Café")
    tagline_fr = db.Column(db.String(200), default="Resto-Café • Marina Cap Monastir — Menu digital intelligent")
    tagline_en = db.Column(db.String(200), default="Resto-Café • Marina Cap Monastir — Smart Digital Menu")
    tagline_ar = db.Column(db.String(200), default="مطعم ومقهى سيدي بوسعيد • مارينا كاب المنستير — قائمة رقمية ذكية")
    description_fr = db.Column(db.Text, default="Bienvenue chez Sidi Bousaid Resto-Café à Marina Cap Monastir. Cette présentation reste modifiable depuis l'espace Administration.")
    description_en = db.Column(db.Text, default="Welcome to Sidi Bousaid Resto-Café at Marina Cap Monastir. This description is configurable via the administration dashboard.")
    description_ar = db.Column(db.Text, default="مرحباً بكم في مطعم ومقهى سيدي بوسعيد في مارينا كاب المنستير. يمكن تعديل هذا الوصف من لوحة التحكم.")
    logo_url = db.Column(db.String(255), default="/static/images/logo-official.png")
    hero_image_url = db.Column(db.String(255), default="/static/images/hero.jpg")
    address = db.Column(db.String(255), default="Marina Cap Monastir, Monastir, Tunisie")
    phone = db.Column(db.String(40), default="")
    whatsapp = db.Column(db.String(40), default="")
    email = db.Column(db.String(120), default="")
    instagram_url = db.Column(db.String(255), default="https://www.instagram.com/sidibousaid_resto/")
    opening_hours = db.Column(db.String(255), default="")
    currency = db.Column(db.String(12), nullable=False, default="TND")
    default_language = db.Column(db.String(8), nullable=False, default="fr")
    supported_languages = db.Column(db.String(40), nullable=False, default="fr,en,ar")
    ordering_enabled = db.Column(db.Boolean, nullable=False, default=True)
    demo_notice_enabled = db.Column(db.Boolean, nullable=False, default=True)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    def to_public_dict(self, lang: str = "fr") -> dict:
        return {
            "name": self.name,
            "tagline": getattr(self, f"tagline_{lang}", None) or self.tagline_fr or "",
            "description": getattr(self, f"description_{lang}", None) or self.description_fr or "",
            "logo_url": self.logo_url or "/static/images/logo-official.png",
            "hero_image_url": self.hero_image_url or "/static/images/hero.jpg",
            "address": self.address or "",
            "phone": self.phone or "",
            "whatsapp": self.whatsapp or "",
            "email": self.email or "",
            "instagram_url": self.instagram_url or "",
            "opening_hours": self.opening_hours or "",
            "currency": self.currency,
            "default_language": self.default_language,
            "supported_languages": [s.strip() for s in (self.supported_languages or "fr,en,ar").split(",") if s.strip()],
            "ordering_enabled": self.ordering_enabled,
            "demo_notice_enabled": self.demo_notice_enabled,
        }

    def to_admin_dict(self) -> dict:
        data = self.to_public_dict("fr")
        data.update({
            "tagline_fr": self.tagline_fr or "",
            "tagline_en": self.tagline_en or "",
            "tagline_ar": self.tagline_ar or "",
            "description_fr": self.description_fr or "",
            "description_en": self.description_en or "",
            "description_ar": self.description_ar or "",
        })
        return data


class ActivityLog(db.Model):
    __tablename__ = "activity_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    username = db.Column(db.String(64), default="system")
    action = db.Column(db.String(80), nullable=False)
    details = db.Column(db.String(255), default="")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "username": self.username,
            "action": self.action,
            "details": self.details,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
