from types import SimpleNamespace

from app import agent_tools as t

CTX = SimpleNamespace(state={"user_id": "tester"})


def test_search_with_budget():
    r = t.search_products(category="Headphones", max_price=4000)
    assert r["count"] == 2
    assert r["products"][0]["rating"] >= r["products"][1]["rating"]


def test_compare():
    r = t.compare_products(["p004", "p005"])
    assert r["cheapest"] == "p004"
    assert r["highest_rated"] == "p005"
    assert r["price_gap"] == 2491


def test_compare_needs_two_and_valid_ids():
    assert t.compare_products(["p004"])["status"] == "error"
    assert t.compare_products(["p004", "zzz"])["status"] == "error"


def test_cart_order_track_via_tools():
    assert t.add_to_cart("p004", 2, CTX)["cart"]["total"] == 2998
    order = t.place_order(CTX)["order"]
    assert order["status"] == "Placed"
    assert t.track_order(order["order_id"].lower())["order"]["order_id"] == order["order_id"]
    assert t.list_my_orders(CTX)["count"] == 1


def test_tool_errors_are_returned_not_raised():
    assert t.place_order(CTX)["status"] == "error"
    assert t.add_to_cart("nope", 1, CTX)["status"] == "error"
    assert t.track_order("ORD-NOPE")["status"] == "error"
