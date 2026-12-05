"""Business logic. The API routes AND the AI agent tools (Step 3) both call these."""
import uuid
from datetime import datetime, timezone

from app.store import get_store

STAGES = ["Placed", "Packed", "Shipped", "Out for delivery", "Delivered"]
STAGE_MINUTES = [0, 2, 5, 10, 20]  # demo timing: order moves forward over 20 minutes


class ShopError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


def search_products(q=None, category=None, max_price=None):
    items = get_store().list_products()
    if q:
        ql = q.lower()
        items = [p for p in items if ql in p["name"].lower() or ql in p["brand"].lower()]
    if category:
        items = [p for p in items if p["category"].lower() == category.lower()]
    if max_price is not None:
        items = [p for p in items if p["price"] <= max_price]
    return items


def view_cart(user_id):
    store = get_store()
    lines, total = [], 0
    for it in store.get_cart(user_id):
        p = store.get_product(it["product_id"])
        if not p:
            continue
        sub = p["price"] * it["qty"]
        total += sub
        lines.append({"product_id": p["id"], "name": p["name"], "price": p["price"],
                      "qty": it["qty"], "subtotal": sub})
    return {"user_id": user_id, "items": lines, "total": total}


def add_to_cart(user_id, product_id, qty=1):
    if qty < 1:
        raise ShopError("Quantity must be at least 1")
    store = get_store()
    p = store.get_product(product_id)
    if not p:
        raise ShopError("Product not found", 404)
    cart = store.get_cart(user_id)
    line = next((i for i in cart if i["product_id"] == product_id), None)
    if line:
        line["qty"] += qty
    else:
        line = {"product_id": product_id, "qty": qty}
        cart.append(line)
    if line["qty"] > p["stock"]:
        raise ShopError("Only %d in stock" % p["stock"])
    store.save_cart(user_id, cart)
    return view_cart(user_id)


def remove_from_cart(user_id, product_id):
    store = get_store()
    cart = [i for i in store.get_cart(user_id) if i["product_id"] != product_id]
    store.save_cart(user_id, cart)
    return view_cart(user_id)


def _with_status(order):
    created = datetime.fromisoformat(order["created_at"])
    minutes = (datetime.now(timezone.utc) - created).total_seconds() / 60
    idx = max(i for i, m in enumerate(STAGE_MINUTES) if minutes >= m)
    timeline = [{"stage": s, "done": i <= idx} for i, s in enumerate(STAGES)]
    return dict(order, status=STAGES[idx], timeline=timeline)


def place_order(user_id):
    store = get_store()
    cart = view_cart(user_id)
    if not cart["items"]:
        raise ShopError("Your cart is empty")
    done = []
    for line in cart["items"]:
        if store.adjust_stock(line["product_id"], -line["qty"]):
            done.append(line)
        else:
            for d in done:  # roll back stock already taken
                store.adjust_stock(d["product_id"], d["qty"])
            raise ShopError("Not enough stock for %s" % line["name"])
    order = {
        "order_id": "ORD-" + uuid.uuid4().hex[:8].upper(),
        "user_id": user_id,
        "items": cart["items"],
        "total": cart["total"],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    store.create_order(order)
    store.save_cart(user_id, [])
    return _with_status(order)


def track_order(order_id):
    order = get_store().get_order(order_id)
    if not order:
        raise ShopError("Order not found", 404)
    return _with_status(order)


def list_orders(user_id):
    orders = get_store().list_orders(user_id)
    orders.sort(key=lambda o: o["created_at"], reverse=True)
    return [_with_status(o) for o in orders]
