from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse

from app.config import settings
from app.routers import cart, chat, orders, products
from app.services import ShopError

STATIC = Path(__file__).resolve().parent / "static"

app = FastAPI(title="CartPilot", version="0.4.0")
app.include_router(products.router, prefix="/api")
app.include_router(cart.router, prefix="/api")
app.include_router(orders.router, prefix="/api")
app.include_router(chat.router, prefix="/api")


@app.exception_handler(ShopError)
async def shop_error_handler(request: Request, exc: ShopError):
    return JSONResponse(status_code=exc.status, content={"detail": exc.message})


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/health")
def health():
    return {"status": "ok", "env": settings.app_env, "storage": settings.storage_backend}
