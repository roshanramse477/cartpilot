from pydantic import BaseModel
from fastapi import APIRouter

from app import services

router = APIRouter(tags=["cart"])


class CartAdd(BaseModel):
    user_id: str
    product_id: str
    qty: int = 1


@router.get("/cart/{user_id}")
def get_cart(user_id: str):
    return services.view_cart(user_id)


@router.post("/cart")
def add_item(body: CartAdd):
    return services.add_to_cart(body.user_id, body.product_id, body.qty)


@router.delete("/cart/{user_id}/{product_id}")
def remove_item(user_id: str, product_id: str):
    return services.remove_from_cart(user_id, product_id)
