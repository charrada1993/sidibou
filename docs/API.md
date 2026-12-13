# Sidi Bou Saïd Resto — REST API Reference

All API responses return JSON with a consistent envelope:

```json
{
  "ok": true,
  "data": {}
}
```

Errors return an appropriate HTTP status code (`400`, `401`, `403`, `404`, `409`, `429`, `500`) and:

```json
{
  "ok": false,
  "error": "Human-readable error message"
}
```

## Public Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/settings` | Public restaurant settings (never exposes secrets or admin data) |
| `GET` | `/api/categories?lang=fr` | Active categories ordered by `display_order` |
| `GET` | `/api/dishes?lang=fr&category=&q=&diet=&allergen_free=&sort=&available_only=` | Filterable, searchable, sortable dish list |
| `GET` | `/api/dishes/<id>?lang=fr` | Full dish details (increments `view_count` when `track=1`) |
| `GET` | `/api/menu?lang=fr` | Combined payload (settings, categories, dishes, allergens) |
| `GET` | `/api/recommendations?lang=fr&diet=&favorites=&dish_id=` | Transparent rule-based smart recommendations |
| `GET` | `/api/translations/<lang>` | UI translation dictionary (`fr`, `en`, `ar`) |

## Ordering Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `POST` | `/api/orders` | Submit a new order (prices recomputed server-side using `Decimal`) |
| `GET` | `/api/orders/<order_number_or_id>` | Retrieve submitted order summary |

## Authentication Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `POST` | `/api/admin/login` | Authenticate administrator (rate-limited) |
| `POST` | `/api/admin/logout` | Clear administrator session (CSRF-protected) |

## Protected Admin Endpoints
Require authenticated admin session. State-changing endpoints require `X-CSRF-Token`.

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/admin/dashboard` | Summary KPIs, recent orders, recent activity |
| `GET` | `/api/admin/dishes` | List all dishes (including hidden/unavailable) |
| `POST` | `/api/admin/dishes` | Create dish with optional multilingual translations & allergens |
| `PUT` | `/api/admin/dishes/<id>` | Update dish (price, availability, translations, featured, etc.) |
| `DELETE` | `/api/admin/dishes/<id>` | Delete dish |
| `POST` | `/api/admin/upload` | Secure image upload (PNG/JPG/JPEG/WEBP, max 4 MB) |
| `GET` | `/api/admin/categories` | List all categories |
| `POST` | `/api/admin/categories` | Create category |
| `PUT` | `/api/admin/categories/<id>` | Update category |
| `DELETE` | `/api/admin/categories/<id>` | Delete empty category |
| `GET` | `/api/admin/orders` | List orders (optional `?status=`) |
| `PUT` | `/api/admin/orders/<id>/status` | Update order status (`pending`, `confirmed`, `preparing`, `ready`, `completed`, `cancelled`) |
| `GET` | `/api/admin/qr/tables` | List tables with QR URLs and scan counts |
| `POST` | `/api/admin/qr/tables` | Create table with dynamic QR code |
| `PUT` | `/api/admin/qr/tables/<id>` | Rename or activate/deactivate table |
| `DELETE` | `/api/admin/qr/tables/<id>` | Delete table |
| `GET` | `/api/admin/analytics` | Real DB-backed analytics (scans, views, top dishes, volume) |
| `GET` | `/api/admin/settings` | Read editable restaurant settings |
| `PUT` | `/api/admin/settings` | Update editable restaurant settings |
