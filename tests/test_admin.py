import io


def test_admin_dish_crud_and_availability(admin_client):
    headers = {"X-CSRF-Token": admin_client.csrf_token}
    cats = admin_client.get("/api/admin/categories").get_json()["data"]
    cat_id = cats[0]["id"]

    # Create
    cr = admin_client.post("/api/admin/dishes", headers=headers, json={
        "name": "Plat Test Méditerranéen",
        "category_id": cat_id,
        "price": "18.50",
        "short_description": "Test description",
        "allergens_verified": True,
        "allergen_codes": ["fish"],
    })
    assert cr.status_code == 201
    dish_id = cr.get_json()["data"]["id"]

    # Update availability
    up = admin_client.put(f"/api/admin/dishes/{dish_id}", headers=headers, json={
        "price": "21.00",
        "is_available": False,
    })
    assert up.status_code == 200
    assert up.get_json()["data"]["price"] == "21.00"
    assert up.get_json()["data"]["is_available"] is False

    # Delete
    dl = admin_client.delete(f"/api/admin/dishes/{dish_id}", headers=headers)
    assert dl.status_code == 200


def test_admin_order_status_and_qr_image(admin_client):
    headers = {"X-CSRF-Token": admin_client.csrf_token}
    dishes = admin_client.get("/api/dishes").get_json()["data"]
    o = admin_client.post("/api/orders", json={"items": [{"dish_id": dishes[0]["id"], "quantity": 1}]}).get_json()["data"]

    st = admin_client.put(f"/api/admin/orders/{o['id']}/status", headers=headers, json={"status": "confirmed"})
    assert st.status_code == 200
    assert st.get_json()["data"]["status"] == "confirmed"

    bad = admin_client.put(f"/api/admin/orders/{o['id']}/status", headers=headers, json={"status": "invalid"})
    assert bad.status_code == 400

    tables = admin_client.get("/api/admin/qr/tables").get_json()["data"]
    img_r = admin_client.get(f"/api/admin/qr/tables/{tables[0]['id']}/image")
    assert img_r.status_code == 200
    assert img_r.mimetype == "image/png"


def test_invalid_file_upload_rejected(admin_client):
    headers = {"X-CSRF-Token": admin_client.csrf_token}
    data = {"file": (io.BytesIO(b"not an image script"), "evil.php")}
    r = admin_client.post("/api/admin/upload", headers=headers, data=data, content_type="multipart/form-data")
    assert r.status_code == 400
