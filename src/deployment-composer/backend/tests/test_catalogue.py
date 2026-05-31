from __future__ import annotations


def test_list_catalogue_returns_products(client):
    r = client.get("/api/catalogue")
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    product = data[0]
    assert "shortname" in product
    assert "display_name" in product
    assert "sizes" in product


def test_list_catalogue_contains_flavours(client):
    r = client.get("/api/catalogue")
    assert r.status_code == 200
    data = r.json()
    acme = next(p for p in data if p["shortname"] == "acme-crm")
    small = next(s for s in acme["sizes"] if s["shortname"] == "small")
    flavour_names = [f["shortname"] for f in small["flavours"]]
    assert "appserver" in flavour_names
    assert "dbserver" in flavour_names


def test_get_flavour_detail_returns_servers(client):
    r = client.get("/api/catalogue/acme-crm/small/appserver")
    assert r.status_code == 200
    data = r.json()
    assert data["shortname"] == "appserver"
    assert "servers" in data
    assert len(data["servers"]) >= 1
    server = data["servers"][0]
    assert "system" in server
    assert "cpu" in server
    assert "memory" in server
    assert "disk" in server


def test_get_flavour_detail_unknown_returns_404(client):
    r = client.get("/api/catalogue/acme-crm/small/nonexistent")
    assert r.status_code == 404


def test_get_flavour_detail_unknown_product_returns_404(client):
    r = client.get("/api/catalogue/unknown-product/small/appserver")
    assert r.status_code == 404
