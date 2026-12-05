from pydantic import BaseModel
from fastapi import APIRouter

from app import services

router = APIRouter(tags=["orders"])


class OrderCreate(BaseModel):
    user_id: str


@router.post("/orders")
def create_order(body: OrderCreate):
    return services.place_order(body.user_id)


@router.get("/orders")
def list_orders(user_id: str):
    return {"items": services.list_orders(user_id)}


@router.get("/orders/{order_id}")
def get_order(order_id: str):
    return services.track_order(order_id)
