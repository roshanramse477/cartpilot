import json
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException

router = APIRouter(tags=["products"])

_DATA = Path(__file__).resolve().parent.parent / "data" / "products.json"
# Step 1 reads the seed file. Step 2 swaps this for DynamoDB.
PRODUCTS = json.loads(_DATA.read_text(encoding="utf-8"))


@router.get("/products")
def list_products(
    q: Optional[str] = None,
    category: Optional[str] = None,
    max_price: Optional[float] = None,
):
    items = PRODUCTS
    if q:
        ql = q.lower()
        items = [p for p in items if ql in p["name"].lower() or ql in p["brand"].lower()]
    if category:
        items = [p for p in items if p["category"].lower() == category.lower()]
    if max_price is not None:
        items = [p for p in items if p["price"] <= max_price]
    return {"count": len(items), "items": items}


@router.get("/products/{product_id}")
def get_product(product_id: str):
    for p in PRODUCTS:
        if p["id"] == product_id:
            return p
    raise HTTPException(status_code=404, detail="Product not found")
