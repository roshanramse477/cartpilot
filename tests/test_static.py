from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_home_page_is_served():
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert "CartPilot" in r.text
