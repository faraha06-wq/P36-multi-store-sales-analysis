
from datetime import date
from types import SimpleNamespace

import pandas as pd
import pytest

from backend import analytics


def test_sales_by_store(monkeypatch):
    data = pd.DataFrame([
        {"store_id": "MAG001", "order_date": "2026-01-01",
         "total_orders": 10, "total_revenue": 1000},
        {"store_id": "MAG001", "order_date": "2026-01-02",
         "total_orders": 5, "total_revenue": 500},
        {"store_id": "MAG002", "order_date": "2026-01-01",
         "total_orders": 8, "total_revenue": 800}
    ])

    monkeypatch.setattr(
        analytics, "load_daily_counters", lambda: data
    )

    result = analytics.sales_by_store()

    assert len(result) == 2
    assert result.loc[result.store_id == "MAG001", "total_orders"].iloc[0] == 15
    assert result.loc[result.store_id == "MAG001", "total_revenue"].iloc[0] == 1500


def test_sales_by_day(monkeypatch):
    data = pd.DataFrame([
        {"store_id": "MAG001", "order_date": "2026-01-01",
         "total_orders": 10, "total_revenue": 1000},
        {"store_id": "MAG002", "order_date": "2026-01-01",
         "total_orders": 5, "total_revenue": 500}
    ])

    monkeypatch.setattr(
        analytics, "load_daily_counters", lambda: data
    )

    result = analytics.sales_by_day()

    assert len(result) == 1
    assert result.iloc[0]["total_orders"] == 15
    assert result.iloc[0]["total_revenue"] == 1500


def test_sales_by_status(monkeypatch):
    data = pd.DataFrame([
        {"status": "COMPLETED"},
        {"status": "COMPLETED"},
        {"status": "CANCELLED"}
    ])

    monkeypatch.setattr(
        analytics, "load_orders", lambda: data
    )

    result = analytics.sales_by_status()

    assert result.set_index("status").loc["COMPLETED", "total_orders"] == 2
    assert result.set_index("status").loc["CANCELLED", "total_orders"] == 1


def test_sales_by_payment(monkeypatch):
    data = pd.DataFrame([
        {"payment_method": "CARD"},
        {"payment_method": "CARD"},
        {"payment_method": "CASH"}
    ])

    monkeypatch.setattr(
        analytics, "load_orders", lambda: data
    )

    result = analytics.sales_by_payment()

    assert result.set_index("payment_method").loc["CARD", "total_orders"] == 2
    assert result.set_index("payment_method").loc["CASH", "total_orders"] == 1


def test_global_statistics(monkeypatch):
    data = pd.DataFrame([
        {"store_id": "MAG001", "total_orders": 10, "total_revenue": 1000},
        {"store_id": "MAG002", "total_orders": 5, "total_revenue": 500}
    ])

    monkeypatch.setattr(
        analytics, "load_daily_counters", lambda: data
    )

    result = analytics.global_statistics()

    assert result["total_orders"] == 15
    assert result["total_revenue"] == 1500
    assert result["average_order"] == 100
    assert result["total_stores"] == 2


def test_filtered_orders_rejects_invalid_dates():
    with pytest.raises(ValueError):
        analytics.get_filtered_orders(
            store_id="MAG001",
            start_date=date(2026, 12, 10),
            end_date=date(2026, 1, 1)
        )


def test_empty_statistics(monkeypatch):
    monkeypatch.setattr(
        analytics, "load_daily_counters", lambda: pd.DataFrame()
    )

    result = analytics.global_statistics()

    assert result == {
        "total_orders": 0,
        "total_revenue": 0,
        "average_order": 0,
        "total_stores": 0
    }
