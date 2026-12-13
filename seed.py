"""
Idempotent database seeding script for Sidi Bou Saïd Resto — Smart Digital Experience.

IMPORTANT:
- Unverified restaurant contact info (address, phone, WhatsApp, opening hours) is left blank
  so it can be configured by the owner in /admin/settings.
- Seeded dishes are explicitly marked `is_demo=True` and `image_is_illustrative=True`.
- Admin password is read from ADMIN_PASSWORD env var (or generated randomly on first boot
  and printed once to stdout if not set).
"""
import json
import os
import secrets
from decimal import Decimal
from extensions import db
from models.category import Category
from models.dish import Allergen, Dish, DishAllergen, DishTranslation
from models.settings import RestaurantSettings
from models.table import Table
from models.user import User


ALLERGENS = [
    ("gluten", "Gluten", "Gluten", "غلوتين"),
    ("dairy", "Lactose / Lait", "Dairy / Milk", "حليب / ألبان"),
    ("eggs", "Œufs", "Eggs", "بيض"),
    ("fish", "Poisson", "Fish", "سمك"),
    ("shellfish", "Crustacés", "Shellfish", "قشريات"),
    ("nuts", "Fruits à coque", "Tree nuts", "مكسرات"),
    ("sesame", "Sésame", "Sesame", "سمسم"),
]

CATEGORIES = [
    ("entrees", "Entrées", "Appetizers", "المقبلات", "Pour bien commencer votre repas", "Start your meal the Mediterranean way", "لبداية شهية", "/static/images/starters.jpg", 1),
    ("salades", "Salades", "Salads", "السلطات", "Fraîcheur de saison & huile d'olive", "Seasonal freshness & olive oil", "سلطات طازجة بزيت الزيتون", "/static/images/starters.jpg", 2),
    ("specialites-tunisiennes", "Spécialités Tunisiennes", "Tunisian Specialties", "الأطباق التونسية", "Recettes traditionnelles revisitées", "Traditional Tunisian recipes", "أطباق تونسية أصيلة", "/static/images/couscous.jpg", 3),
    ("fruits-de-mer", "Fruits de Mer", "Seafood", "مأكولات بحرية", "Pêche méditerranéenne (Démo)", "Mediterranean catch (Demo)", "خيرات البحر المتوسط (تجريبي)", "/static/images/dorade.jpg", 4),
    ("grillades", "Grillades", "Grills", "المشويات", "Cuisson à la braise & herbes", "Char-grilled specialties", "مشويات على الفحم", "/static/images/dorade.jpg", 5),
    ("pates", "Pâtes", "Pasta", "المعكرونة", "Sauces méditerranéennes maison", "Mediterranean pasta dishes", "معكرونة بنكهات متوسطية", "/static/images/pasta.jpg", 6),
    ("desserts", "Desserts", "Desserts", "الحلويات", "Douceurs orientales & méditerranéennes", "Oriental & Mediterranean sweets", "حلويات شرقية ومتوسطية", "/static/images/tea_dessert.jpg", 7),
    ("boissons-fraiches", "Boissons Fraîches", "Cold Drinks", "مشروبات باردة", "Citronnades et rafraîchissements", "Fresh lemonades & coolers", "عصائر ومشروبات منعشة", "/static/images/tea_dessert.jpg", 8),
    ("boissons-chaudes", "Boissons Chaudes", "Hot Drinks", "مشروبات ساخنة", "Thé aux pignons & cafés", "Pine-nut mint tea & coffees", "شاي بالصنوبر وقهوة", "/static/images/tea_dessert.jpg", 9),
]

DEMO_DISHES = [
    {
        "category": "entrees",
        "price": "9.00",
        "image": "/static/images/starters.jpg",
        "prep": 12,
        "featured": True,
        "popular": True,
        "badge": "popular",
        "allergens_verified": True,
        "allergens": ["gluten", "eggs", "fish"],
        "diet": {"seafood": True},
        "options": [{"label": "Extra citron", "extra_price": "0.00"}],
        "fr": ("Brik à l'Œuf & Thon (Démo)", "Feuille de malsouka croustillante, thon, œuf et câpres.", "Brik tunisien doré servi chaud avec quartier de citron frais. Plat de démonstration à valider.", "Malsouka, œuf, thon, câpres, persil, citron"),
        "en": ("Tuna & Egg Brik (Demo)", "Crispy malsouka pastry filled with tuna, egg, and capers.", "Golden Tunisian brik served hot with fresh lemon wedge. Demo item.", "Malsouka pastry, egg, tuna, capers, parsley, lemon"),
        "ar": ("بريك بالتن والبيض (تجريبي)", "ورقة ملسوقة مقرمشة محشوة بالتن والبيض والكبار.", "بريك تونسي ذهبي يقدم ساخناً مع شريحة ليمون. صنف تجريبي.", "ملسوقة، بيض، تن، كبار، معدنوس، ليمون"),
    },
    {
        "category": "salades",
        "price": "11.00",
        "image": "/static/images/starters.jpg",
        "prep": 10,
        "popular": True,
        "allergens_verified": True,
        "allergens": [],
        "diet": {"vegetarian": True, "vegan": True, "gluten_free": True, "dairy_free": True},
        "options": [{"label": "Sans harissa", "extra_price": "0.00"}, {"label": "Bien épicée", "extra_price": "0.00"}],
        "fr": ("Salade Méchouia (Démo)", "Poivrons et tomates grillés, huile d'olive, ail et carvi.", "Salade tunisienne grillée au feu doux, olives et câpres. Plat de démonstration.", "Poivrons grillés, tomates, ail, huile d'olive, carvi, olives"),
        "en": ("Mechouia Salad (Demo)", "Char-grilled peppers and tomatoes with olive oil and caraway.", "Smoky Tunisian salad topped with olives and capers. Demo item.", "Grilled peppers, tomatoes, garlic, olive oil, caraway, olives"),
        "ar": ("سلطة مشوية (تجريبي)", "فلفل وطماطم مشوية مع زيت الزيتون والثوم والكروية.", "سلطة تونسية مشوية تقدم مع الزيتون والكبار. صنف تجريبي.", "فلفل مشوي، طماطم، ثوم، زيت زيتون، كروية، زيتون"),
    },
    {
        "category": "specialites-tunisiennes",
        "price": "28.00",
        "image": "/static/images/couscous.jpg",
        "prep": 25,
        "featured": True,
        "popular": True,
        "special": True,
        "badge": "signature",
        "allergens_verified": True,
        "allergens": ["gluten"],
        "diet": {},
        "options": [{"label": "Sauce piquante à part", "extra_price": "0.00"}],
        "fr": ("Couscous Royal Tunisien (Démo)", "Semoule fine, viande mijotée, pois chiches et légumes fondants.", "Couscous traditionnel parfumé aux épices douces et servi en céramique artisanale. Plat de démonstration.", "Semoule de blé, viande, pois chiches, courge, carottes, épices"),
        "en": ("Tunisian Royal Couscous (Demo)", "Fine semolina with braised meat, chickpeas, and vegetables.", "Traditional couscous delicately spiced and served in Tunisian ceramic. Demo item.", "Wheat semolina, meat, chickpeas, pumpkin, carrots, spices"),
        "ar": ("كسكسي تونسي ملكي (تجريبي)", "سميد ناعم مع لحم مطهو وحمص وخضار موسمية.", "كسكسي تونسي تقليدي يقدم في صحن خزفي أصيل. صنف تجريبي.", "سميد، لحم، حمص، قرع، جزر، بهارات"),
    },
    {
        "category": "specialites-tunisiennes",
        "price": "24.00",
        "image": "/static/images/couscous.jpg",
        "prep": 20,
        "allergens_verified": False,
        "allergens": [],
        "diet": {"spicy": True},
        "options": [],
        "fr": ("Ojja aux Merguez (Démo)", "Sauce tomate épicée à l'harissa, merguez grillées et œuf.", "Classique tunisien servi chaud dans un plat en terre cuite. Allergènes à confirmer.", "Tomates, harissa, poivrons, ail, merguez, œuf"),
        "en": ("Merguez Ojja (Demo)", "Spiced tomato-harissa sauce with grilled merguez and egg.", "Classic Tunisian skillet served sizzling. Allergens pending confirmation.", "Tomatoes, harissa, peppers, garlic, merguez, egg"),
        "ar": ("عجة بالمرقاز (تجريبي)", "صلصة طماطم حارة بالهريسة مع مرقاز مشوي وبيض.", "طبق تونسي تقليدي يقدم ساخناً. يرجى تأكيد مسببات الحساسية.", "طماطم، هريسة، فلفل، ثوم، مرقاز، بيض"),
    },
    {
        "category": "fruits-de-mer",
        "price": "35.00",
        "image": "/static/images/dorade.jpg",
        "prep": 25,
        "featured": True,
        "popular": True,
        "badge": "signature",
        "allergens_verified": True,
        "allergens": ["fish"],
        "diet": {"gluten_free": True, "dairy_free": True, "seafood": True},
        "options": [{"label": "Accompagnement légumes grillés", "extra_price": "0.00"}, {"label": "Accompagnement riz safrané", "extra_price": "3.00"}],
        "fr": ("Dorade Grillée Méditerranéenne (Démo)", "Dorade entière grillée au citron, romarin et légumes rôtis.", "Poisson grillé à la flamme, filet d'huile d'olive extra vierge. Plat de démonstration.", "Dorade, citron, romarin, huile d'olive, courgette, poivrons"),
        "en": ("Grilled Mediterranean Sea Bream (Demo)", "Whole grilled sea bream with charred lemon, rosemary, and vegetables.", "Flame-grilled fish finished with extra virgin olive oil. Demo item.", "Sea bream, lemon, rosemary, olive oil, zucchini, peppers"),
        "ar": ("دوراد مشوية على الطريقة المتوسطية (تجريبي)", "سمكة دوراد مشوية كاملة مع الليمون وإكليل الجبل وخضار مشوية.", "سمك مشوي طازج مع زيت الزيتون البكر. صنف تجريبي.", "سمك دوراد، ليمون، إكليل الجبل، زيت زيتون، خضار مشوية"),
    },
    {
        "category": "fruits-de-mer",
        "price": "38.00",
        "image": "/static/images/dorade.jpg",
        "prep": 22,
        "special": True,
        "badge": "offer",
        "allergens_verified": True,
        "allergens": ["shellfish"],
        "diet": {"gluten_free": True, "dairy_free": True, "spicy": True, "seafood": True},
        "options": [{"label": "Douce", "extra_price": "0.00"}, {"label": "Piquante", "extra_price": "0.00"}],
        "fr": ("Crevettes Grillées à l'Ail & Citron (Démo)", "Crevettes saisies à l'huile d'olive, ail confit et persil.", "Servies avec citron grillé et salade verte fraîche. Plat de démonstration.", "Crevettes, ail, persil, citron, huile d'olive, piment doux"),
        "en": ("Grilled Garlic & Lemon Prawns (Demo)", "Seared prawns with olive oil, garlic, parsley, and chili.", "Served with charred lemon and crisp side salad. Demo item.", "Prawns, garlic, parsley, lemon, olive oil, chili"),
        "ar": ("جمبري مشوي بالثوم والليمون (تجريبي)", "جمبري مشوي بزيت الزيتون والثوم والمعدنوس.", "يقدم مع ليمون مشوي وسلطة طازجة. صنف تجريبي.", "جمبري، ثوم، معدنوس، ليمون، زيت زيتون"),
    },
    {
        "category": "grillades",
        "price": "32.00",
        "image": "/static/images/dorade.jpg",
        "prep": 22,
        "popular": True,
        "allergens_verified": True,
        "allergens": [],
        "diet": {"gluten_free": True, "dairy_free": True},
        "options": [{"label": "Saignant", "extra_price": "0.00"}, {"label": "À point", "extra_price": "0.00"}, {"label": "Bien cuit", "extra_price": "0.00"}],
        "fr": ("Assiette Grillade Mixte (Démo)", "Assortiment de viandes grillées aux herbes méditerranéennes.", "Servie avec légumes grillés et sauce maison. Plat de démonstration.", "Viandes sélectionnées, romarin, thym, huile d'olive, légumes"),
        "en": ("Mixed Grill Platter (Demo)", "Assortment of Mediterranean herb-marinated grilled meats.", "Served with roasted seasonal vegetables. Demo item.", "Selected meats, rosemary, thyme, olive oil, vegetables"),
        "ar": ("طبق مشويات مشكلة (تجريبي)", "تشكيلة لحوم مشوية متبلة بأعشاب متوسطية.", "يقدم مع خضار مشوية طازجة. صنف تجريبي.", "لحوم مشوية، إكليل الجبل، زعتر، زيت زيتون، خضار"),
    },
    {
        "category": "pates",
        "price": "29.00",
        "image": "/static/images/pasta.jpg",
        "prep": 18,
        "featured": True,
        "popular": True,
        "badge": "daily_special",
        "allergens_verified": True,
        "allergens": ["gluten", "shellfish", "fish"],
        "diet": {"dairy_free": True, "seafood": True},
        "options": [{"label": "Sans piment", "extra_price": "0.00"}, {"label": "Légèrement épicée", "extra_price": "0.00"}],
        "fr": ("Spaghetti aux Fruits de Mer (Démo)", "Crevettes, calamars, moules, tomates cerises et persil frais.", "Pâtes al dente enrobées d'une sauce tomate méditerranéenne. Plat de démonstration.", "Pâtes de blé, crevettes, calamars, moules, tomates cerises, ail, persil"),
        "en": ("Mediterranean Seafood Pasta (Demo)", "Al dente spaghetti with prawns, calamari, mussels, and cherry tomatoes.", "Finished with garlic, olive oil, and fresh parsley. Demo item.", "Wheat pasta, prawns, calamari, mussels, cherry tomatoes, garlic, parsley"),
        "ar": ("سباغيتي بفواكه البحر (تجريبي)", "معكرونة مع الجمبري والكالاماري والمحار والطماطم الكرزية.", "محضّرة بزيت الزيتون والثوم والمعدنوس الطازج. صنف تجريبي.", "معكرونة، جمبري، كالاماري، محار، طماطم كرزية، ثوم، معدنوس"),
    },
    {
        "category": "pates",
        "price": "19.00",
        "image": "/static/images/pasta.jpg",
        "prep": 15,
        "allergens_verified": True,
        "allergens": ["gluten"],
        "diet": {"vegetarian": True, "vegan": True, "dairy_free": True},
        "options": [],
        "fr": ("Penne Arrabbiata Méditerranéenne (Démo)", "Sauce tomate mijotée, ail, basilic et piment doux.", "Option végétarienne savoureuse. Plat de démonstration.", "Penne, tomates, ail, basilic, huile d'olive, piment"),
        "en": ("Mediterranean Penne Arrabbiata (Demo)", "Slow-simmered tomato sauce with garlic, basil, and chili.", "Flavorful plant-based pasta dish. Demo item.", "Penne pasta, tomatoes, garlic, basil, olive oil, chili"),
        "ar": ("بيني أرابياتا متوسطية (تجريبي)", "صلصة طماطم متبلة بالثوم والريحان والفلفل الحار.", "خيار نباتي لذيذ. صنف تجريبي.", "معكرونة بيني، طماطم، ثوم، ريحان، زيت زيتون، فلفل"),
    },
    {
        "category": "desserts",
        "price": "10.00",
        "image": "/static/images/tea_dessert.jpg",
        "prep": 5,
        "featured": True,
        "allergens_verified": True,
        "allergens": ["gluten", "nuts", "dairy"],
        "diet": {"vegetarian": True},
        "options": [],
        "fr": ("Assiette de Pâtisseries Tunisiennes (Démo)", "Sélection de baklava et makroudh au miel et fruits secs.", "Douceurs traditionnelles idéales avec un thé aux pignons. Plat de démonstration.", "Pâte fine, amandes, pistaches, miel, semoule, dattes"),
        "en": ("Tunisian Pastry Selection (Demo)", "Assortment of baklava and honeyed makroudh with nuts.", "Traditional sweets ideal alongside mint tea. Demo item.", "Phyllo pastry, almonds, pistachios, honey, semolina, dates"),
        "ar": ("تشكيلة حلويات تونسية (تجريبي)", "اختيار من البقلاوة والمقروض بالعسل والمكسرات.", "حلويات تقليدية مثالية مع الشاي بالنعناع والصنوبر. صنف تجريبي.", "رقائق، لوز، فستق، عسل، سميد، تمر"),
    },
    {
        "category": "boissons-chaudes",
        "price": "7.50",
        "image": "/static/images/tea_dessert.jpg",
        "prep": 6,
        "featured": True,
        "popular": True,
        "special": True,
        "badge": "signature",
        "allergens_verified": True,
        "allergens": ["nuts"],
        "diet": {"vegetarian": True, "vegan": True, "gluten_free": True, "dairy_free": True},
        "options": [{"label": "Peu sucré", "extra_price": "0.00"}, {"label": "Normal", "extra_price": "0.00"}],
        "fr": ("Thé à la Menthe aux Pignons (Démo)", "Thé vert infusé à la menthe fraîche et pignons torréfiés.", "L'incontournable ambiance Sidi Bou Saïd. Boisson de démonstration.", "Thé vert, menthe fraîche, sucre, pignons de pin"),
        "en": ("Tunisian Mint Tea with Pine Nuts (Demo)", "Fragrant green tea infused with fresh mint and pine nuts.", "Iconic Sidi Bou Saïd café classic. Demo drink.", "Green tea, fresh mint, sugar, pine nuts"),
        "ar": ("شاي بالنعناع والصنوبر (تجريبي)", "شاي أخضر منعش بالنعناع الطازج وحبات الصنوبر المحمصة.", "رمز الضيافة في سيدي بوسعيد. مشروب تجريبي.", "شاي أخضر، نعناع طازج، سكر، صنوبر"),
    },
    {
        "category": "boissons-fraiches",
        "price": "6.50",
        "image": "/static/images/tea_dessert.jpg",
        "prep": 4,
        "allergens_verified": True,
        "allergens": [],
        "diet": {"vegetarian": True, "vegan": True, "gluten_free": True, "dairy_free": True},
        "options": [{"label": "Avec menthe", "extra_price": "0.00"}],
        "fr": ("Citronnade Maison Fraîche (Démo)", "Citrons pressés, menthe fraîche et eau glacée.", "Boisson désaltérante servie bien fraîche. Démo.", "Citrons frais, eau, sucre léger, menthe"),
        "en": ("Fresh House Lemonade (Demo)", "Pressed lemons with fresh mint over ice.", "Crisp Mediterranean refresher. Demo drink.", "Fresh lemons, water, light sugar, mint"),
        "ar": ("ليموناضة منزلية طازجة (تجريبي)", "ليمون طازج مع نعناع ومياه مثلجة.", "مشروب منعش يقدّم بارداً. تجريبي.", "ليمون طازج، ماء، سكر خفيف، نعناع"),
    },
]


def ensure_seed_data(verbose: bool = True) -> None:
    # 1. Restaurant settings
    if not RestaurantSettings.query.first():
        db.session.add(RestaurantSettings())
        db.session.commit()

    # 2. Allergens
    allergen_map: dict[str, Allergen] = {}
    for code, n_fr, n_en, n_ar in ALLERGENS:
        a = Allergen.query.filter_by(code=code).first()
        if not a:
            a = Allergen(code=code, name_fr=n_fr, name_en=n_en, name_ar=n_ar)
            db.session.add(a)
            db.session.flush()
        allergen_map[code] = a

    # 3. Categories
    cat_map: dict[str, Category] = {}
    for slug, n_fr, n_en, n_ar, d_fr, d_en, d_ar, img, order in CATEGORIES:
        c = Category.query.filter_by(slug=slug).first()
        if not c:
            c = Category(
                slug=slug,
                name_fr=n_fr, name_en=n_en, name_ar=n_ar,
                description_fr=d_fr, description_en=d_en, description_ar=d_ar,
                image=img, display_order=order, is_active=True,
            )
            db.session.add(c)
            db.session.flush()
        cat_map[slug] = c

    # 4. Demo dishes (only if table is empty so owner edits are preserved)
    if Dish.query.count() == 0:
        for item in DEMO_DISHES:
            fr_name, fr_short, fr_desc, fr_ing = item["fr"]
            diet = item.get("diet", {})
            dish = Dish(
                category_id=cat_map[item["category"]].id,
                name=fr_name,
                short_description=fr_short,
                description=fr_desc,
                ingredients_text=fr_ing,
                price=Decimal(item["price"]),
                image=item["image"],
                image_is_illustrative=True,
                preparation_time=item.get("prep"),
                is_available=True,
                is_hidden=False,
                is_featured=bool(item.get("featured")),
                is_popular=bool(item.get("popular")),
                is_special_offer=bool(item.get("special")),
                is_demo=True,
                allergens_verified=bool(item.get("allergens_verified")),
                is_vegetarian=bool(diet.get("vegetarian")),
                is_vegan=bool(diet.get("vegan")),
                is_gluten_free=bool(diet.get("gluten_free")),
                is_dairy_free=bool(diet.get("dairy_free")),
                is_spicy=bool(diet.get("spicy")),
                is_seafood=bool(diet.get("seafood")),
                badge_key=item.get("badge", ""),
                options_json=json.dumps(item.get("options", []), ensure_ascii=False),
            )
            db.session.add(dish)
            db.session.flush()

            for lang_key in ("fr", "en", "ar"):
                n, s, d_txt, ing = item[lang_key]
                db.session.add(DishTranslation(
                    dish_id=dish.id,
                    lang=lang_key,
                    name=n,
                    short_description=s,
                    description=d_txt,
                    ingredients_text=ing,
                ))

            for a_code in item.get("allergens", []):
                if a_code in allergen_map:
                    db.session.add(DishAllergen(dish_id=dish.id, allergen_id=allergen_map[a_code].id))

    # 5. Demo tables
    if Table.query.count() == 0:
        for i in range(1, 5):
            db.session.add(Table(
                name=f"Table 0{i}",
                code=f"T0{i}",
                seats=4 if i <= 2 else 6,
                zone="Terrasse" if i <= 2 else "Salle",
                is_active=True,
            ))

    # 6. Initial admin user (env-driven, never hardcoded password in source)
    if User.query.count() == 0:
        username = os.getenv("ADMIN_USERNAME", "admin").strip()
        email = os.getenv("ADMIN_EMAIL", "admin@sidibousaid-resto.example").strip()
        password = os.getenv("ADMIN_PASSWORD", "").strip()
        generated = False
        if not password:
            password = secrets.token_urlsafe(12)
            generated = True
        admin = User(username=username, email=email, role="admin", is_active=True)
        admin.set_password(password)
        db.session.add(admin)
        if verbose:
            if generated:
                print(f"[SEED] Created initial admin '{username}' with generated password: {password}")
            else:
                print(f"[SEED] Created initial admin '{username}' from ADMIN_PASSWORD env var.")

    db.session.commit()


if __name__ == "__main__":
    from app import create_app
    app = create_app()
    with app.app_context():
        ensure_seed_data(verbose=True)
        print("[SEED] Database ready.")
