def test_public_pages_load(client):
    assert client.get("/").status_code == 200
    assert client.get("/menu").status_code == 200
    assert client.get("/menu?lang=ar").status_code == 200
    assert b'dir="rtl"' in client.get("/menu?lang=ar").data
    assert client.get("/sitemap.xml").status_code == 200
    assert client.get("/robots.txt").status_code == 200


def test_menu_api_and_filters(client):
    r = client.get("/api/menu?lang=fr")
    assert r.status_code == 200
    data = r.get_json()["data"]
    assert len(data["categories"]) >= 5
    assert len(data["dishes"]) >= 10

    # Search
    sr = client.get("/api/dishes?q=couscous&lang=fr")
    assert sr.status_code == 200
    assert any("couscous" in d["name"].lower() for d in sr.get_json()["data"])

    # Strict gluten_free filter must exclude unverified dishes
    gf = client.get("/api/dishes?diet=gluten_free")
    assert gf.status_code == 200
    gf_json = gf.get_json()
    assert gf_json["unverified_excluded"] >= 1
    assert all(d["allergens_verified"] and d["dietary"]["gluten_free"] for d in gf_json["data"])

    # Allergen-free filter must exclude unverified dishes and dishes declaring that allergen
    af = client.get("/api/dishes?allergen_free=gluten,fish")
    assert af.status_code == 200
    af_json = af.get_json()
    assert af_json["unverified_excluded"] >= 1
    for d in af_json["data"]:
        assert d["allergens_verified"]
        codes = {a["code"] for a in d["allergens"]}
        assert not (codes & {"gluten", "fish"})


def test_multilingual_translations(client):
    for lang, expected_dir in [("fr", "ltr"), ("en", "ltr"), ("ar", "rtl")]:
        r = client.get(f"/api/translations/{lang}")
        assert r.status_code == 200
        assert r.get_json()["dir"] == expected_dir


def test_recommendations_api(client):
    r = client.get("/api/recommendations?lang=en&diet=vegetarian")
    assert r.status_code == 200
    sections = r.get_json()["data"]["sections"]
    assert "for_you" in sections
    assert all(d["dietary"]["vegetarian"] for d in sections["for_you"])


def test_qr_scan_identifies_table_and_records_scan(client, admin_client):
    r = client.get("/q/T01", follow_redirects=False)
    assert r.status_code == 302
    assert "table=T01" in r.headers["Location"]

    an = admin_client.get("/api/admin/analytics")
    assert an.status_code == 200
    assert an.get_json()["data"]["totals"]["total_qr_scans"] == 1
