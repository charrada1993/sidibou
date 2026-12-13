def test_order_creation_and_price_integrity(client):
    dishes = client.get("/api/dishes").get_json()["data"]
    dish = dishes[0]
    expected_unit = float(dish["price"])

    # Attempt price manipulation (must be ignored by backend!)
    resp = client.post("/api/orders", json={
        "table_code": "T01",
        "customer_notes": "Sans sel",
        "items": [
            {"dish_id": dish["id"], "quantity": 2, "unit_price": 0.01, "total": 0.02}
        ],
    })
    assert resp.status_code == 201
    order = resp.get_json()["data"]
    assert order["status"] == "pending"
    assert order["table_code"] == "T01"
    assert float(order["total"]) == round(expected_unit * 2, 2)

    # Fetch order
    get_r = client.get(f"/api/orders/{order['order_number']}")
    assert get_r.status_code == 200
    assert get_r.get_json()["data"]["order_number"] == order["order_number"]


def test_invalid_order_quantities_rejected(client):
    dishes = client.get("/api/dishes").get_json()["data"]
    dish_id = dishes[0]["id"]
    for bad_qty in (0, -3, 999, "two", True):
        r = client.post("/api/orders", json={"items": [{"dish_id": dish_id, "quantity": bad_qty}]})
        assert r.status_code == 400
