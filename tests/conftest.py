import os
import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("ADMIN_USERNAME", "testadmin")
os.environ.setdefault("ADMIN_PASSWORD", "StrongTestPass!99")

from app import create_app
from config import TestConfig
from extensions import db
from seed import ensure_seed_data


@pytest.fixture()
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        ensure_seed_data(verbose=False)
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def admin_client(client):
    res = client.post("/api/admin/login", json={
        "username": "testadmin",
        "password": "StrongTestPass!99",
    })
    assert res.status_code == 200
    csrf = res.get_json()["data"]["csrf_token"]
    client.csrf_token = csrf
    return client
