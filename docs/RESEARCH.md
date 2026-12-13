# Sidi Bou Saïd Resto — Restaurant Research & Brand Analysis

## 1. Research Objective & Scope
This document captures the pre-implementation research for **Sidi Bou Saïd Resto — Smart Digital Experience**, targeting the Instagram account:

- **Instagram:** `https://www.instagram.com/sidibousaid_resto/`

## 2. Research Status & Verified Information
| Element | Status | Notes |
| --- | --- | --- |
| Project / Brand Name | Verified (from official logo) | **Sidi Bousaid Resto-Café** |
| Instagram URL | Verified (from brief) | `https://www.instagram.com/sidibousaid_resto/` |
| Direct Instagram Inspection | Unavailable | Chrome DevTools remote debugging was not active in this environment, and public web search returned no indexed bio, address, phone number, menu, or post details specifically for `@sidibousaid_resto`. |
| Logo & Profile Picture | Verified (uploaded by owner) | Official logo saved at `static/images/logo-official.png` (deep navy `#2B456A` & Mediterranean blue `#5D8DC4` scrollwork emblem). |
| Biography & Positioning | Editable | Editable in Admin → Settings (`restaurant_description`). |
| Address & Location | Verified (from official logo) | **Marina Cap Monastir, Monastir, Tunisie** |
| Phone & WhatsApp Number | Missing | Not invented. WhatsApp sharing activates automatically once a valid number is configured in Admin → Settings. |
| Opening Hours | Missing | Not invented. Editable in Admin → Settings. |
| Actual Menu Items & Prices | Missing | Not invented as verified facts. Clearly flagged **demonstration data** (`is_demo = True`) is pre-loaded so the Smart Menu, filters, cart, ordering, QR, and analytics work end-to-end immediately. |
| Customer Testimonials | Missing | Omitted from hardcoded verified claims. The homepage clearly omits unverified testimonials. |
| Real Food & Venue Photography | Missing | Illustrative Mediterranean-inspired visuals are generated locally under `static/images/` and transparently labeled as illustrative until replaced via Admin → Dishes / Settings. |

## 3. Visual Branding Analysis & Design Direction
Inspired by the iconic Mediterranean aesthetic of Sidi Bou Saïd (whitewashed walls, cerulean doors, golden sunlight, terracotta/brass accents):

| Token | Value | Role |
| --- | --- | --- |
| Mediterranean Blue | `#176B87` | Primary brand color, CTAs, active tabs, accents |
| Deep Navy | `#123047` | Headings, footer, hero overlays, dark contrast |
| Pure White | `#FFFFFF` | Cards, surfaces, clean negative space |
| Warm Ivory | `#F8F6F0` | Page background, subtle warmth |
| Warm Gold | `#C6A15B` | Featured badges, dividers, star/chef highlights |
| Soft Gray | `#EAEAEA` | Borders, dividers, muted surfaces |

### Typography
- **Headings (Latin):** `Playfair Display` (serif, elegant editorial feel) with Georgia fallback.
- **Body (Latin):** `Plus Jakarta Sans` / `Inter` (clean sans-serif for mobile readability).
- **Arabic (RTL):** `Cairo` / `Tajawal` (modern, crisp Arabic legibility with proper RTL mirroring).

## 4. Suggested Menu Categories (Demo Structure)
Because verified restaurant categories from `@sidibousaid_resto` were not publicly accessible, the application seeds an editable Tunisian & Mediterranean demonstration structure:
1. Entrées (Appetizers)
2. Salades (Salads)
3. Spécialités Tunisiennes (Tunisian Specialties)
4. Fruits de Mer (Seafood)
5. Grillades (Grills)
6. Pâtes (Pasta)
7. Desserts
8. Boissons Fraîches (Cold Drinks)
9. Boissons Chaudes (Hot Drinks)

Every category, dish, price (TND), ingredient, allergen tag, dietary label, and translation (`fr`, `en`, `ar`) can be edited or removed in `/admin`.

## 5. Allergen & Dietary Safety Policy
- **No dish is claimed allergen-free without verified ingredient data.**
- Dishes whose allergen information has not been verified by staff are marked `allergens_verified = False`.
- When a customer enables strict allergen/dietary filters, unverified items are excluded (or transparently explained), with a prominent disclaimer advising guests with severe allergies to confirm directly with restaurant staff.

## 6. Design Recommendations
- **Mobile-first QR experience:** Large touch targets (≥ 44px), sticky horizontal category bar, floating cart button, instant client-side search, and fast lazy-loaded images.
- **True multilingual RTL support:** French default (`fr`), English (`en`), and Arabic (`ar`) with automatic `dir="rtl"` switching, persisted in `localStorage` and session.
- **Clear demo transparency:** Subtle badge on demonstration dishes/data that disappears automatically when real verified dishes are added or edited by the owner.

## 7. Information Needed From Restaurant Owner
To replace all configurable placeholders with verified data, please provide:
1. Official logo (PNG/SVG) and profile photo.
2. Instagram screenshots or exported menu PDF/images.
3. Verified street address, Google Maps link, phone number, and WhatsApp number.
4. Opening hours (days and hours).
5. Verified dish list with prices (TND), ingredients, and confirmed allergen information.
6. High-resolution interior, terrace, and dish photos.
