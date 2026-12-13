from routes.main import main_bp
from routes.menu import menu_api_bp
from routes.orders import orders_api_bp
from routes.auth import auth_bp
from routes.admin import admin_bp
from routes.qr import qr_bp
from routes.analytics import analytics_bp

ALL_BLUEPRINTS = [
    main_bp,
    menu_api_bp,
    orders_api_bp,
    auth_bp,
    admin_bp,
    qr_bp,
    analytics_bp,
]
