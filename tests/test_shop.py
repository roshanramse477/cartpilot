from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
U = "user1"


def add(pid="p004", qty=1):
    return client.post("/api/cart", json={"user_id": U, "product_id": pid, "qty": qty})


def test_add_to_cart_total():
    r = add("p004", 2)
    assert r.status_code == 200
    assert r.json()["total"] == 2998


def test_unknown_product_404():
    assert add("nope").status_code == 404


def test_over_stock_rejected():
    assert add("p004", 999).status_code == 400


def test_empty_cart_cannot_order():
    r = client.post("/api/orders", json={"user_id": U})
    assert r.status_code == 400


def test_place_order_flow():
    add("p004", 2)
    r = client.post("/api/orders", json={"user_id": U})
    assert r.status_code == 200
    order = r.json()
    assert order["status"] == "Placed"
    assert order["total"] == 2998
    assert client.get("/api/cart/" + U).json()["items"] == []
    assert client.get("/api/products/p004").json()["stock"] == 23
    t = client.get("/api/orders/" + order["order_id"])
    assert t.status_code == 200
    assert len(client.get("/api/orders", params={"user_id": U}).json()["items"]) == 1


def test_track_unknown_order():
    assert client.get("/api/orders/ORD-NOPE").status_code == 404
