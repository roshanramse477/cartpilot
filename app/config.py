from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "local"
    aws_region: str = "ap-southeast-2"
    ddb_products_table: str = "cartpilot-products"
    ddb_orders_table: str = "cartpilot-orders"
    ddb_carts_table: str = "cartpilot-carts"
    google_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    storage_backend: str = "local"  # "local" or "dynamodb"
    local_db_path: str = "local_db.json"


settings = Settings()
