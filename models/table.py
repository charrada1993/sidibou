from extensions import db
from models.base import utcnow


class Table(db.Model):
    __tablename__ = "tables"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(60), nullable=False)
    code = db.Column(db.String(32), unique=True, nullable=False, index=True)
    seats = db.Column(db.Integer, nullable=True, default=4)
    zone = db.Column(db.String(60), default="Salle")
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    scans = db.relationship("QRScan", back_populates="table", cascade="all, delete-orphan", lazy="dynamic")
    orders = db.relationship("Order", back_populates="table", lazy="dynamic")

    def to_dict(self, base_url: str = "") -> dict:
        qr_url = f"{base_url}/q/{self.code}" if base_url else f"/q/{self.code}"
        return {
            "id": self.id,
            "name": self.name,
            "code": self.code,
            "seats": self.seats,
            "zone": self.zone or "",
            "is_active": self.is_active,
            "scan_count": self.scans.count(),
            "order_count": self.orders.count(),
            "qr_url": qr_url,
            "qr_image_url": f"/api/admin/qr/tables/{self.id}/image",
            "print_url": f"/admin/tables/{self.id}/print",
        }


class QRScan(db.Model):
    __tablename__ = "qr_scans"

    id = db.Column(db.Integer, primary_key=True)
    table_id = db.Column(db.Integer, db.ForeignKey("tables.id", ondelete="CASCADE"), nullable=False, index=True)
    language = db.Column(db.String(8), default="fr")
    user_agent = db.Column(db.String(200), default="")
    scanned_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    table = db.relationship("Table", back_populates="scans")
