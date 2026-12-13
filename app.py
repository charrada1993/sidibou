from flask import Flask, jsonify, render_template, request
from config import Config
from extensions import db, limiter
from routes import ALL_BLUEPRINTS
from services.translation import load_translations


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    limiter.init_app(app)

    for bp in ALL_BLUEPRINTS:
        app.register_blueprint(bp)

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        if request.path.startswith("/static/"):
            response.headers.setdefault("Cache-Control", "public, max-age=86400")
        return response

    @app.errorhandler(404)
    def handle_404(err):
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "error": "Resource not found"}), 404
        return render_template("errors/404.html", t=load_translations("fr")), 404

    @app.errorhandler(413)
    def handle_413(err):
        return jsonify({"ok": False, "error": "Uploaded file exceeds maximum allowed size"}), 413

    @app.errorhandler(429)
    def handle_429(err):
        return jsonify({"ok": False, "error": "Too many requests. Please slow down."}), 429

    @app.errorhandler(500)
    def handle_500(err):
        db.session.rollback()
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "error": "Internal server error"}), 500
        return render_template("errors/500.html", t=load_translations("fr")), 500

    with app.app_context():
        import models  # noqa: F401
        db.create_all()
        if not app.config.get("TESTING"):
            # Seed on boot so the app works on hosts without a pre-deploy phase
            # (e.g. Render Free plan). ensure_seed_data is idempotent.
            from seed import ensure_seed_data
            ensure_seed_data()

    return app


app = create_app()

if __name__ == "__main__":
    with app.app_context():
        from seed import ensure_seed_data
        ensure_seed_data()
    app.run(host="127.0.0.1", port=5000, debug=True)
