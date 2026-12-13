# Sidi Bou Saïd Resto — Smart Digital Experience

A complete, responsive, multilingual (**FR / EN / AR** with Arabic RTL) Smart Menu web application built with **HTML5, CSS3, Vanilla JS, Python 3, Flask, SQLite, SQLAlchemy, REST API, and dynamic QR Codes**.

> **Data Transparency Note:** Because `@sidibousaid_resto` on Instagram could not be inspected directly in this environment, seeded dishes, prices, and illustrative photographs are clearly labeled as **demonstration data** (`is_demo = True`). Unverified contact information (address, phone, WhatsApp, opening hours) is left blank for owner configuration via `/admin/settings`. See [docs/RESEARCH.md](docs/RESEARCH.md).

## Windows Quick Start

```powershell
# 1. Create and activate virtual environment
python -m venv venv
venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment variables (optional but recommended)
copy .env.example .env
# Edit .env and set SECRET_KEY and ADMIN_PASSWORD

# 4. Initialize database, demo data, and initial admin user
python seed.py

# 5. Start the application
python app.py
```

Open:
- **Customer Website:** `http://127.0.0.1:5000`
- **Smart Digital Menu:** `http://127.0.0.1:5000/menu`
- **Admin Dashboard:** `http://127.0.0.1:5000/admin` (redirects to `/admin/login`)

## Features Implemented
- **Premium Mediterranean Homepage:** Full-screen hero, featured dishes, categories, story, special offers, illustrative culinary gallery, contact placeholders, and Instagram link.
- **Interactive Smart Menu:** Instant search (name, ingredient, category), sticky category bar, sorting (popularity, price asc/desc, alphabetical), dietary filters, strict allergen-safety filtering (never claims unverified dishes are allergen-free), favorites, and dish detail modal with options.
- **Multilingual & RTL:** French (default), English, and Arabic with full RTL mirroring (`dir="rtl"`) and Cairo typography.
- **Rule-Based Smart Recommendations:** Transparently uses time of day, popularity, active dietary filters, special offers, and session favorites.
- **Dynamic Table QR Codes:** `/q/<code>` records real scans in SQLite, identifies the table, and opens the menu. Download PNG or print table labels from `/admin/tables`.
- **Ordering System (No Online Payment):** Interactive cart, server-side `Decimal` price computation (prevents price tampering), order status workflow, toggleable ordering, and optional WhatsApp message builder.
- **Protected Administration Dashboard:** PBKDF2/scrypt password hashing, session auth, CSRF protection, rate limiting, secure validated image uploads (PNG/JPG/JPEG/WEBP, max 4 MB), full dish & category CRUD, order management, real DB-backed analytics, and restaurant settings.

## Running Automated Tests

```powershell
pytest -v
```

## Documentation
- [Research & Brand Analysis](docs/RESEARCH.md)
- [Technical Architecture](docs/ARCHITECTURE.md)
- [REST API Reference](docs/API.md)
