from fastapi import FastAPI

from app.config import settings
from app.routers import products

app = FastAPI(title="CartPilot", version="0.1.0")
app.include_router(products.router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok", "env": settings.app_env}
