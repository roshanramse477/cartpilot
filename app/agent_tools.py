"""Tools the AI agent can call. Plain functions: ADK reads the signature + docstring.
Each returns a dict. They call app.services, the same code the REST API uses."""
from typing import List

from app import services
from app.services import ShopError


def _uid(tool_context):
    return tool_context.state.get("user_id", "guest")


def _slim(p):
    return {k: p[k] for k in ("id", "name", "brand", "category", "price", "rating", "specs", "stock")}


def list_categories() -> dict:
    """List the product categories available in the store."""
    cats = sorted({p["category"] for p in services.search_products()})
    return {"status": "ok", "categories": cats}


def search_products(query: str = "", category: str = "", max_price: float = 0.0) -> dict:
    """Search the store catalog.

    Args:
        query: Words to match in product name or brand. Empty means any.
        category: Exact category such as Smartphones, Headphones, Laptops,
            Smartwatches or Home. Empty means any.
        max_price: Maximum price in rupees. Use 0 for no limit.

    Returns:
        A dict with up to 8 matching products, best rated first.
    """
    items = services.search_products(query or None, category or None, max_price or None)
    items = sorted(items, key=lambda p: p["rating"], reverse=True)[:8]
    return {"status": "ok", "count": len(items), "products": [_slim(p) for p in items]}


def compare_products(product_ids: List[str]) -> dict:
    """Compare two or more products side by side on price and rating.

    Args:
        product_ids: Product ids (like p004) to compare. Minimum 2.

    Returns:
        The products plus the cheapest one and the highest rated one.
    """
    from app.store import get_store

    if len(product_ids) < 2:
        return {"status": "error", "message": "Give at least 2 product ids to compare."}
    found = [get_store().get_product(i) for i in product_ids]
    missing = [i for i, p in zip(product_ids, found) if p is None]
    if missing:
        return {"status": "error", "message": "Unknown product ids: " + ", ".join(missing)}
    cheapest = min(found, key=lambda p: p["price"])
    best = max(found, key=lambda p: p["rating"])
    return {
        "status": "ok",
        "products": [_slim(p) for p in found],
        "cheapest": cheapest["id"],
        "highest_rated": best["id"],
        "price_gap": max(p["price"] for p in found) - cheapest["price"],
    }


def add_to_cart(product_id: str, qty: int, tool_context) -> dict:
    """Add a product to the current user's cart.

    Args:
        product_id: The product id, for example p004.
        qty: How many to add (at least 1).

    Returns:
        The updated cart with line items and total.
    """
    try:
        return {"status": "ok", "cart": services.add_to_cart(_uid(tool_context), product_id, qty)}
    except ShopError as e:
        return {"status": "error", "message": e.message}


def view_cart(tool_context) -> dict:
    """Show what is currently in the user's cart, with the total."""
    return {"status": "ok", "cart": services.view_cart(_uid(tool_context))}


def remove_from_cart(product_id: str, tool_context) -> dict:
    """Remove a product from the user's cart.

    Args:
        product_id: The product id to remove.
    """
    return {"status": "ok", "cart": services.remove_from_cart(_uid(tool_context), product_id)}


def place_order(tool_context) -> dict:
    """Place an order for everything in the user's cart. This spends the user's
    money, so call it ONLY after the user has clearly confirmed the cart and total.

    Returns:
        The created order with its order_id, total and status.
    """
    try:
        return {"status": "ok", "order": services.place_order(_uid(tool_context))}
    except ShopError as e:
        return {"status": "error", "message": e.message}


def track_order(order_id: str) -> dict:
    """Get the live status and timeline of an order.

    Args:
        order_id: The order id such as ORD-1A2B3C4D.
    """
    try:
        return {"status": "ok", "order": services.track_order(order_id.strip().upper())}
    except ShopError as e:
        return {"status": "error", "message": e.message}


def list_my_orders(tool_context) -> dict:
    """List all past orders of the current user, newest first."""
    orders = services.list_orders(_uid(tool_context))
    return {"status": "ok", "count": len(orders), "orders": orders}


ALL_TOOLS = [
    list_categories, search_products, compare_products, add_to_cart,
    view_cart, remove_from_cart, place_order, track_order, list_my_orders,
]
