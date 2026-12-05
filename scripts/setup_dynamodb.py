"""Create the 3 DynamoDB tables and load the product catalog.
Run once:  python -m scripts.setup_dynamodb
Safe to run again (skips tables that already exist)."""
import json

import boto3
from botocore.exceptions import ClientError

from app.config import settings
from app.store import SEED, _to_ddb

ddb = boto3.resource("dynamodb", region_name=settings.aws_region)


def make_table(name, key, gsi=None):
    try:
        kwargs = dict(
            TableName=name,
            KeySchema=[{"AttributeName": key, "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": key, "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        if gsi:
            kwargs["AttributeDefinitions"].append({"AttributeName": gsi, "AttributeType": "S"})
            kwargs["GlobalSecondaryIndexes"] = [{
                "IndexName": gsi + "-index",
                "KeySchema": [{"AttributeName": gsi, "KeyType": "HASH"}],
                "Projection": {"ProjectionType": "ALL"},
            }]
        t = ddb.create_table(**kwargs)
        t.wait_until_exists()
        print("created", name)
    except ClientError as e:
        if e.response["Error"]["Code"] == "ResourceInUseException":
            print("exists ", name)
        else:
            raise
    return ddb.Table(name)


products = make_table(settings.ddb_products_table, "id")
make_table(settings.ddb_carts_table, "user_id")
make_table(settings.ddb_orders_table, "order_id", gsi="user_id")

items = json.loads(SEED.read_text(encoding="utf-8"))
with products.batch_writer() as bw:
    for it in items:
        bw.put_item(Item=_to_ddb(it))
print("seeded %d products" % len(items))
