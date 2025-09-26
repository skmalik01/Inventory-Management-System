import pytest
from app import app, db


@pytest.fixture
def client(tmp_path, monkeypatch):
    app.config["TESTING"] = True
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
        yield client
        with app.app_context():
            db.drop_all()

def create_product_helper(client, name="Widget", stock=10, threshold=5):
    resp = client.post("/products", json={
        "name": name,
        "description": "A product",
        "stock_quantity": stock,
        "low_stock_threshold": threshold,
    })
    assert resp.status_code == 201
    return resp.get_json()

def test_increase_stock(client):
    p = create_product_helper(client, stock=5)
    pid = p["id"]
    resp = client.post(f"/products/{pid}/increase", json={"amount": 3})
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["stock_quantity"] == 8

def test_decrease_stock_success(client):
    p = create_product_helper(client, stock=5)
    pid = p["id"]
    resp = client.post(f"/products/{pid}/decrease", json={"amount": 2})
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["stock_quantity"] == 3

def test_decrease_stock_insufficient(client):
    p = create_product_helper(client, stock=2)
    pid = p["id"]
    resp = client.post(f"/products/{pid}/decrease", json={"amount": 5})
    assert resp.status_code == 400
    assert b"Insufficient stock" in resp.data

def test_decrease_stock_exact_zero(client):
    p = create_product_helper(client, stock=3)
    pid = p["id"]
    resp = client.post(f"/products/{pid}/decrease", json={"amount": 3})
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["stock_quantity"] == 0

def test_update_cannot_set_negative_stock(client):
    p = create_product_helper(client, stock=5)
    pid = p["id"]
    resp = client.put(f"/products/{pid}", json={"stock_quantity": -10})
    assert resp.status_code == 400

def test_low_stock_endpoint(client):
    p1 = create_product_helper(client, name="A", stock=2, threshold=5)
    p2 = create_product_helper(client, name="B", stock=10, threshold=5)
    resp = client.get("/products/low_stock")
    assert resp.status_code == 200
    data = resp.get_json()
    ids = [d["id"] for d in data]
    assert p1["id"] in ids
    assert p2["id"] not in ids