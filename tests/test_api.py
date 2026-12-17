
from datetime import date
from types import SimpleNamespace

import pandas as pd
from fastapi.testclient import TestClient

from backend.main import app
from backend import main


client = TestClient(app)


def test_home():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["message"] == "API P36 fonctionne correctement"


def test_statistics(monkeypatch):
    monkeypatch.setattr(
        main,
        "global_statistics",
        lambda: {
            "total_orders": 5000,
            "total_revenue": 66280160.0,
            "average_order": 13256.03,
            "total_stores": 10
        }
    )

    response = client.get("/statistics")

    assert response.status_code == 200
    assert response.json()["total_orders"] == 5000
    assert response.json()["total_stores"] == 10


def test_sales_stores(monkeypatch):
    data = pd.DataFrame([
        {
            "store_id": "MAG001",
            "total_orders": 487,
            "total_revenue": 6756150.0
        }
    ])

    monkeypatch.setattr(main, "sales_by_store", lambda: data)

    response = client.get("/sales/stores")

    assert response.status_code == 200
    assert response.json()[0]["store_id"] == "MAG001"
    assert response.json()[0]["total_orders"] == 487


def test_stores(monkeypatch):
    monkeypatch.setattr(
        main,
        "get_stores",
        lambda: [
            {
                "store_id": "MAG001",
                "name": "Magasin Khénifra",
                "city": "Khénifra"
            }
        ]
    )

    response = client.get("/stores")

    assert response.status_code == 200
    assert response.json()[0]["store_id"] == "MAG001"


def test_orders_iso_date(monkeypatch):
    class CassandraDate:
        days_from_epoch = 20454

    data = pd.DataFrame([
        {
            "store_id": "MAG001",
            "order_date": CassandraDate(),
            "order_ts": "2026-01-01T10:00:00",
            "order_id": "test-order-001",
            "customer_id": "CUST001",
            "status": "COMPLETED",
            "total_amount": 100.0,
            "payment_method": "CARD"
        }
    ])

    monkeypatch.setattr(
        main,
        "get_filtered_orders",
        lambda **kwargs: data
    )

    response = client.get(
        "/orders",
        params={
            "store_id": "MAG001",
            "start_date": "2026-01-01",
            "end_date": "2026-01-02"
        }
    )

    assert response.status_code == 200
    assert response.json()[0]["order_date"] == (
        date(1970, 1, 1) +
        __import__("datetime").timedelta(days=20454)
    ).isoformat()


def test_orders_invalid_date_range(monkeypatch):
    def invalid_dates(**kwargs):
        raise ValueError("La date de début doit précéder la date de fin.")

    monkeypatch.setattr(main, "get_filtered_orders", invalid_dates)

    response = client.get(
        "/orders",
        params={
            "store_id": "MAG001",
            "start_date": "2026-12-10",
            "end_date": "2026-01-01"
        }
    )

    assert response.status_code == 400


def test_orders_missing_dates():
    response = client.get("/orders")

    assert response.status_code == 422
