import hmac
import secrets
import uuid
from functools import wraps
from pathlib import Path
from flask import current_app, jsonify, redirect, request, session, url_for
from werkzeug.utils import secure_filename

ALLOWED_MIME_PREFIXES = ("image/png", "image/jpeg", "image/webp")


def get_csrf_token() -> str:
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


def verify_csrf_token() -> bool:
    expected = session.get("csrf_token")
    if not expected:
        return False
    provided = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token") or ""
    if not provided and request.is_json:
        payload = request.get_json(silent=True) or {}
        if isinstance(payload, dict):
            provided = str(payload.get("csrf_token") or "")
    return hmac.compare_digest(str(expected), str(provided))


def require_csrf(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if current_app.config.get("TESTING") and request.headers.get("X-Test-Skip-CSRF") == "1":
            return fn(*args, **kwargs)
        if not verify_csrf_token():
            return jsonify({"ok": False, "error": "Invalid or missing CSRF token"}), 403
        return fn(*args, **kwargs)
    return wrapper


def current_admin_id():
    return session.get("admin_user_id")


def admin_login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_admin_id():
            if request.path.startswith("/api/"):
                return jsonify({"ok": False, "error": "Authentication required"}), 401
            return redirect(url_for("auth.login_page", next=request.path))
        return fn(*args, **kwargs)
    return wrapper


def allowed_image_filename(filename: str) -> bool:
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config.get("ALLOWED_IMAGE_EXTENSIONS", {"png", "jpg", "jpeg", "webp"})


def save_uploaded_image(file_storage) -> tuple[bool, str]:
    if not file_storage or not file_storage.filename:
        return False, "No file selected"
    filename = secure_filename(file_storage.filename)
    if not allowed_image_filename(filename):
        return False, "Unsupported file type. Allowed: PNG, JPG, JPEG, WEBP"
    mime = (file_storage.mimetype or "").lower()
    if mime and not mime.startswith(ALLOWED_MIME_PREFIXES):
        return False, "Invalid image MIME type"

    ext = filename.rsplit(".", 1)[1].lower()
    # Validate actual image bytes using Pillow
    try:
        from PIL import Image
        file_storage.stream.seek(0)
        with Image.open(file_storage.stream) as img:
            img.verify()
        file_storage.stream.seek(0)
    except Exception:
        return False, "File is not a valid image"

    unique_name = f"{uuid.uuid4().hex}.{ext}"
    dest_dir = Path(current_app.config["UPLOAD_FOLDER"])
    dest_dir.mkdir(parents=True, exist_ok=True)
    file_storage.save(str(dest_dir / unique_name))
    return True, f"/static/uploads/{unique_name}"
