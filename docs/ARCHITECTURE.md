# Sidi Bou Saïd Resto — Technical Architecture

## 1. Stack
- **Backend:** Python 3.12, Flask 3.x (Blueprints), SQLAlchemy ORM (with SQLite), Werkzeug security, `qrcode` + `Pillow`, `python-dotenv`, `Flask-Limiter`.
- **Frontend:** Semantic HTML5, modular CSS3 (custom design tokens, responsive, RTL), Vanilla JavaScript ES6+ (no React/Vue/Angular).
- **Testing:** `pytest` with Flask test client and isolated in-memory/temp SQLite database.

## 2. Project Layout
```text
sidibou/
├── app.py                  # Flask application factory & entrypoint
├── config.py               # Environment-driven configuration
├── requirements.txt
├── .env.example
├── extensions.py           # Shared db/limiter helpers
├── seed.py                 # Idempotent demo data + initial admin setup
├── models/                 # SQLAlchemy models (13 tables)
│   ├── __init__.py
│   ├── base.py
│   ├── user.py             # Users (admin/staff)
│   ├── category.py         # Categories (multilingual)
│   ├── dish.py             # Dishes, DishTranslations, Ingredients, Allergens, DishAllergens
│   ├── table.py            # Tables, QRScans
│   ├── order.py            # Orders, OrderItems (Decimal money)
│   └── settings.py         # RestaurantSettings, ActivityLogs
├── routes/                 # Flask Blueprints
│   ├── main.py             # /, /menu, /dish/<id>, /q/<code>, /sitemap.xml, /robots.txt
│   ├── menu.py             # Public REST API (/api/menu, /api/categories, /api/dishes, /api/recommendations, /api/settings)
│   ├── orders.py           # Public Order API (POST /api/orders, GET /api/orders/<id>)
│   ├── auth.py             # /admin/login, /api/admin/login, /api/admin/logout
│   ├── admin.py            # Protected /admin/* views + /api/admin/* CRUD
│   ├── qr.py               # QR generation, download PNG, printable label
│   └── analytics.py        # Real DB-backed analytics endpoints
├── services/
│   ├── security.py         # CSRF tokens, auth decorators, upload validation
│   ├── recommendation.py   # Transparent rule-based recommendation engine
│   ├── qr_generator.py     # Dynamic table QR code generator
│   ├── translation.py      # Server-side JSON translation loader
│   └── analytics.py        # Aggregation queries from real DB records
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── menu.html
│   ├── dish.html
│   ├── admin/              # Dedicated protected admin dashboard
│   └── errors/
├── static/
│   ├── css/                # main.css, menu.css, admin.css, responsive.css
│   ├── js/                 # main.js, menu.js, cart.js, recommendations.js, admin.js
│   ├── images/             # Hero, logo, illustrative dish visuals
│   └── uploads/            # Admin-uploaded dish/logo images
├── translations/           # fr.json, en.json, ar.json
├── database/               # smart_menu.db (auto-created)
├── docs/                   # RESEARCH.md, ARCHITECTURE.md, API.md
└── tests/                  # pytest test suite
```

## 3. Database Schema (13 Tables)
1. `users` — admin accounts with PBKDF2/scrypt password hashes (`werkzeug.security`).
2. `categories` — ordered categories with `fr/en/ar` names, descriptions, image, active flag.
3. `dishes` — monetary `price` stored as `Numeric(10, 2)` (Decimal, never float), `preparation_time`, `is_available`, `is_featured`, `is_popular`, `is_demo`, `allergens_verified`, `view_count`, dietary booleans, `category_id`.
4. `dish_translations` — structured `fr`/`en`/`ar` name, short/full description, ingredients text.
5. `ingredients` — normalized ingredient catalog.
6. `allergens` — standard EU-style allergen catalog (gluten, dairy, eggs, nuts, seafood, shellfish, sesame, soy).
7. `dish_allergens` — association table linking `dishes` and `allergens` (with optional note).
8. `tables` — restaurant tables with unique opaque `code`, display name, active flag.
9. `orders` — `order_number`, optional `table_id`, `status`, `subtotal`/`total` (`Numeric(10, 2)`), `customer_notes`, timestamps.
10. `order_items` — snapshot of `dish_id`, `dish_name`, `unit_price`, `quantity`, `line_total`, `selected_options`, `notes`.
11. `restaurant_settings` — single-row configuration for restaurant identity, contact, WhatsApp, hours, currency (`TND`), languages, ordering toggle.
12. `qr_scans` — real scan records linked to `tables` (timestamp, user-agent hash/summary, language).
13. `activity_logs` — audit trail for admin actions (login, CRUD, order status changes, settings updates).

## 4. Security Design
- **Authentication:** Flask session cookies (`HttpOnly`, `SameSite=Lax`) with hashed passwords (`generate_password_hash` / `check_password_hash`).
- **CSRF:** Session-bound CSRF token verified via `X-CSRF-Token` header or hidden form field on state-changing requests.
- **Price Integrity:** Server ignores any client-submitted prices; all order totals are computed strictly from `Decimal` database prices inside a transaction.
- **Uploads:** Extension allowlist (`png`, `jpg`, `jpeg`, `webp`), MIME check, file size cap (4 MB), UUID filenames via `secure_filename`.
- **Rate Limiting:** Applied to `/api/admin/login` and `/api/orders` via `Flask-Limiter`.
- **Headers:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy: strict-origin-when-cross-origin`.
