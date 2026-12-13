from decimal import Decimal
from extensions import db
from models.base import utcnow

ORDER_STATUSES = ("pending", "confirmed", "preparing", "ready", "completed", "cancelled")


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    order_number = db.Column(db.String(32), unique=True, nullable=False, index=True)
    table_id = db.Column(db.Integer, db.ForeignKey("tables.id", ondelete="SET NULL"), nullable=True, index=True)
    status = db.Column(db.String(24), nullable=False, default="pending", index=True)
    subtotal = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    total = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    currency = db.Column(db.String(8), nullable=False, default="TND")
    customer_notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    table = db.relationship("Table", back_populates="orders")
    items = db.relationship("OrderItem", back_populates="order", cascade="all, delete-orphan", lazy="joined")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "order_number": self.order_number,
            "table_id": self.table_id,
            "table_name": self.table.name if self.table else None,
            "table_code": self.table.code if self.table else None,
            "status": self.status,
            "subtotal": f"{Decimal(str(self.subtotal)):.2f}",
            "total": f"{Decimal(str(self.total)):.2f}",
            "currency": self.currency,
            "customer_notes": self.customer_notes or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "items": [item.to_dict() for item in self.items],
        }


class OrderItem(db.Model):
    __tablename__ = "order_items"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True)
    dish_id = db.Column(db.Integer, db.ForeignKey("dishes.id", ondelete="SET NULL"), nullable=True, index=True)
    dish_name = db.Column(db.String(150), nullable=False)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    line_total = db.Column(db.Numeric(10, 2), nullable=False)
    selected_option = db.Column(db.String(120), default="")
    notes = db.Column(db.String(255), default="")

    order = db.relationship("Order", back_populates="items")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "dish_id": self.dish_id,
            "dish_name": self.dish_name,
            "unit_price": f"{Decimal(str(self.unit_price)):.2f}",
            "quantity": self.quantity,
            "line_total": f"{Decimal(str(self.line_total)):.2f}",
            "selected_option": self.selected_option or "",
            "notes": self.notes or "",
        }
