"""Storage layer. LocalStore = JSON file (dev/tests). DynamoStore = AWS DynamoDB."""
import json
import threading
from decimal import Decimal
from pathlib import Path
from typing import Optional

from app.config import settings

SEED = Path(__file__).resolve().parent / "data" / "products.json"


def _to_ddb(obj):
    return json.loads(json.dumps(obj), parse_float=Decimal)


def _from_ddb(obj):
    if isinstance(obj, list):
        return [_from_ddb(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _from_ddb(v) for k, v in obj.items()}
    if isinstance(obj, Decimal):
        return int(obj) if obj == obj.to_integral_value() else float(obj)
    return obj


class LocalStore:
    def __init__(self, path):
        self.path = Path(path)
        self.lock = threading.Lock()
        if not self.path.exists():
            seed = json.loads(SEED.read_text(encoding="utf-8"))
            self._write({"products": seed, "carts": {}, "orders": {}})

    def _read(self):
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _write(self, data):
        self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def list_products(self):
        return self._read()["products"]

    def get_product(self, pid) -> Optional[dict]:
        return next((p for p in self.list_products() if p["id"] == pid), None)

    def adjust_stock(self, pid, delta) -> bool:
        with self.lock:
            d = self._read()
            for p in d["products"]:
                if p["id"] == pid:
                    if p["stock"] + delta < 0:
                        return False
                    p["stock"] += delta
                    self._write(d)
                    return True
        return False

    def get_cart(self, user_id):
        return self._read()["carts"].get(user_id, [])

    def save_cart(self, user_id, items):
        with self.lock:
            d = self._read()
            d["carts"][user_id] = items
            self._write(d)

    def create_order(self, order):
        with self.lock:
            d = self._read()
            d["orders"][order["order_id"]] = order
            self._write(d)
        return order

    def get_order(self, order_id) -> Optional[dict]:
        return self._read()["orders"].get(order_id)

    def list_orders(self, user_id):
        return [o for o in self._read()["orders"].values() if o["user_id"] == user_id]


class DynamoStore:
    def __init__(self):
        import boto3

        ddb = boto3.resource("dynamodb", region_name=settings.aws_region)
        self.products = ddb.Table(settings.ddb_products_table)
        self.carts = ddb.Table(settings.ddb_carts_table)
        self.orders = ddb.Table(settings.ddb_orders_table)

    def list_products(self):
        resp = self.products.scan()
        items = list(resp["Items"])
        while "LastEvaluatedKey" in resp:
            resp = self.products.scan(ExclusiveStartKey=resp["LastEvaluatedKey"])
            items += resp["Items"]
        return _from_ddb(items)

    def get_product(self, pid) -> Optional[dict]:
        return _from_ddb(self.products.get_item(Key={"id": pid}).get("Item"))

    def adjust_stock(self, pid, delta) -> bool:
        from botocore.exceptions import ClientError

        try:
            self.products.update_item(
                Key={"id": pid},
                UpdateExpression="SET stock = stock + :d",
                ConditionExpression="attribute_exists(id) AND stock >= :need",
                ExpressionAttributeValues={":d": delta, ":need": max(-delta, 0)},
            )
            return True
        except ClientError as e:
            if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
                return False
            raise

    def get_cart(self, user_id):
        item = self.carts.get_item(Key={"user_id": user_id}).get("Item")
        return _from_ddb(item["items"]) if item else []

    def save_cart(self, user_id, items):
        self.carts.put_item(Item={"user_id": user_id, "items": _to_ddb(items)})

    def create_order(self, order):
        self.orders.put_item(Item=_to_ddb(order))
        return order

    def get_order(self, order_id) -> Optional[dict]:
        return _from_ddb(self.orders.get_item(Key={"order_id": order_id}).get("Item"))

    def list_orders(self, user_id):
        from boto3.dynamodb.conditions import Key

        r = self.orders.query(
            IndexName="user_id-index", KeyConditionExpression=Key("user_id").eq(user_id)
        )
        return _from_ddb(r["Items"])


_store = None


def get_store():
    global _store
    if _store is None:
        if settings.storage_backend == "dynamodb":
            _store = DynamoStore()
        else:
            _store = LocalStore(settings.local_db_path)
    return _store


def set_store(store):
    global _store
    _store = store
