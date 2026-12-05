from typing import Optional

from fastapi import APIRouter, HTTPException

from app import services
from app.store import get_store

router = APIRouter(tags=["products"])


@router.get("/products")
def list_products(q: Optional[str] = None, category: Optional[str] = None,
                  max_price: Optional[float] = None):
    items = services.search_products(q, category, max_price)
    return {"count": len(items), "items": items}


@router.get("/products/{product_id}")
def get_product(product_id: str):
    p = get_store().get_product(product_id)
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")
    return p
