def test_admin_pages_require_auth(client):
    resp = client.get("/admin/dashboard")
    assert resp.status_code == 302
    assert "/admin/login" in resp.headers["Location"]


def test_admin_api_blocks_unauthorized(client):
    assert client.get("/api/admin/dashboard").status_code == 401
    assert client.get("/api/admin/dishes").status_code == 401
    assert client.get("/api/admin/orders").status_code == 401
    assert client.get("/api/admin/analytics").status_code == 401


def test_invalid_login_rejected(client):
    resp = client.post("/api/admin/login", json={"username": "testadmin", "password": "wrong"})
    assert resp.status_code == 401
    assert resp.get_json()["ok"] is False


def test_valid_login_and_logout(client):
    login = client.post("/api/admin/login", json={
        "username": "testadmin",
        "password": "StrongTestPass!99",
    })
    assert login.status_code == 200
    csrf = login.get_json()["data"]["csrf_token"]
    assert client.get("/api/admin/dashboard").status_code == 200

    # Logout requires CSRF
    assert client.post("/api/admin/logout").status_code == 403
    out = client.post("/api/admin/logout", headers={"X-CSRF-Token": csrf})
    assert out.status_code == 200
    assert client.get("/api/admin/dashboard").status_code == 401
