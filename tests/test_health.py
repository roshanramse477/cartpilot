from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_list_and_filter_products():
    r = client.get("/api/products", params={"category": "Headphones", "max_price": 4000})
    assert r.status_code == 200
    assert r.json()["count"] == 2


def test_product_not_found():
    assert client.get("/api/products/nope").status_code == 404
