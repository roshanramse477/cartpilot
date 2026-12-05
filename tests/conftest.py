import pytest

from app import store as store_module
from app.store import LocalStore


@pytest.fixture(autouse=True)
def fresh_store(tmp_path):
    store_module.set_store(LocalStore(tmp_path / "db.json"))
    yield
    store_module.set_store(None)
