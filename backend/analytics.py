
from datetime import date, timedelta
from threading import Lock
import time

import pandas as pd
from cassandra.concurrent import execute_concurrent_with_args

from backend.db import connect_db, close_db


ORDER_COLUMNS = [
    "store_id",
    "order_date",
    "order_ts",
    "order_id",
    "customer_id",
    "status",
    "total_amount",
    "payment_method"
]

ORDERS_CACHE = {}
CACHE_DURATION = 60
CACHE_LOCK = Lock()


def get_stores():
    session = connect_db()

    try:
        rows = session.execute(
            "SELECT store_id, name, city FROM stores"
        )

        return [
            {
                "store_id": row.store_id,
                "name": row.name,
                "city": row.city
            }
            for row in rows
        ]

    finally:
        close_db()


def _get_order_partitions(session, stores, start_date, end_date):
    query = session.prepare("""
        SELECT order_date
        FROM sales_counters_by_store
        WHERE store_id = ?
    """)

    partitions = []

    for store_id in stores:
        rows = session.execute(query, (store_id,))

        for row in rows:
            order_date = date.fromisoformat(str(row.order_date))

            if start_date <= order_date <= end_date:
                partitions.append((store_id, row.order_date))

    return partitions


def _load_orders_parallel(session, stores, start_date, end_date):
    session.default_timeout = 60

    partitions = _get_order_partitions(
        session,
        stores,
        start_date,
        end_date
    )

    if not partitions:
        return []

    query = session.prepare("""
        SELECT store_id, order_date, order_ts, order_id,
               customer_id, status, total_amount, payment_method
        FROM orders_by_store_day
        WHERE store_id = ? AND order_date = ?
    """)

    data = []
    batch_size = 100

    for index in range(0, len(partitions), batch_size):
        batch = partitions[index:index + batch_size]

        results = execute_concurrent_with_args(
            session,
            query,
            batch,
            concurrency=4,
            raise_on_first_error=True
        )

        for success, rows in results:
            for row in rows:
                data.append({
                    "store_id": row.store_id,
                    "order_date": str(row.order_date),
                    "order_ts": row.order_ts,
                    "order_id": str(row.order_id),
                    "customer_id": row.customer_id,
                    "status": row.status,
                    "total_amount": float(row.total_amount),
                    "payment_method": row.payment_method
                })

    return data


def load_orders(start_date=None, end_date=None):
    if start_date is None:
        start_date = date.today() - timedelta(days=367)

    if end_date is None:
        end_date = date.today()

    if start_date > end_date:
        raise ValueError(
            "La date de début doit précéder la date de fin."
        )

    cache_key = (start_date, end_date)

    with CACHE_LOCK:
        cached = ORDERS_CACHE.get(cache_key)

        if cached is not None:
            cached_time, cached_df = cached

            if time.monotonic() - cached_time < CACHE_DURATION:
                return cached_df.copy()

        session = connect_db()

        try:
            stores = [
                row.store_id
                for row in session.execute(
                    "SELECT store_id FROM stores"
                )
            ]

            data = _load_orders_parallel(
                session,
                stores,
                start_date,
                end_date
            )

            df = pd.DataFrame(data, columns=ORDER_COLUMNS)

            ORDERS_CACHE.clear()
            ORDERS_CACHE[cache_key] = (
                time.monotonic(),
                df.copy()
            )

            return df

        finally:
            close_db()


def load_daily_counters():
    session = connect_db()

    try:
        stores = session.execute(
            "SELECT store_id FROM stores"
        ).all()

        query = session.prepare("""
            SELECT order_date, orders_count, revenue_cents
            FROM sales_counters_by_store
            WHERE store_id = ?
        """)

        data = []

        for store in stores:
            rows = session.execute(
                query,
                (store.store_id,)
            )

            for row in rows:
                data.append({
                    "store_id": store.store_id,
                    "order_date": str(row.order_date),
                    "total_orders": row.orders_count or 0,
                    "total_revenue": (row.revenue_cents or 0) / 100
                })

        return pd.DataFrame(
            data,
            columns=[
                "store_id",
                "order_date",
                "total_orders",
                "total_revenue"
            ]
        )

    finally:
        close_db()


def get_filtered_orders(
    store_id=None,
    start_date=None,
    end_date=None
):
    if start_date is None:
        start_date = date.today() - timedelta(days=365)

    if end_date is None:
        end_date = date.today()

    if start_date > end_date:
        raise ValueError(
            "La date de début doit précéder la date de fin."
        )

    session = connect_db()

    try:
        if store_id:
            stores = [store_id]
        else:
            stores = [
                row.store_id
                for row in session.execute(
                    "SELECT store_id FROM stores"
                )
            ]

        data = _load_orders_parallel(
            session,
            stores,
            start_date,
            end_date
        )

        df = pd.DataFrame(data, columns=ORDER_COLUMNS)

        if not df.empty:
            df = df.sort_values(
                "order_ts",
                ascending=False
            ).reset_index(drop=True)

        return df

    finally:
        close_db()


def sales_by_store():
    df = load_daily_counters()

    if df.empty:
        return pd.DataFrame(
            columns=["store_id", "total_orders", "total_revenue"]
        )

    return df.groupby("store_id", as_index=False).agg(
        total_orders=("total_orders", "sum"),
        total_revenue=("total_revenue", "sum")
    )


def sales_by_store_period(start_date, end_date):
    df = load_daily_counters()

    if df.empty:
        return pd.DataFrame(
            columns=["store_id", "total_orders", "total_revenue"]
        )

    df = df[
        (pd.to_datetime(df["order_date"]).dt.date >= start_date)
        & (pd.to_datetime(df["order_date"]).dt.date <= end_date)
    ]

    if df.empty:
        return pd.DataFrame(
            columns=["store_id", "total_orders", "total_revenue"]
        )

    return df.groupby("store_id", as_index=False).agg(
        total_orders=("total_orders", "sum"),
        total_revenue=("total_revenue", "sum")
    )


def sales_by_day():
    df = load_daily_counters()

    if df.empty:
        return pd.DataFrame(
            columns=["order_date", "total_orders", "total_revenue"]
        )

    return df.groupby("order_date", as_index=False).agg(
        total_orders=("total_orders", "sum"),
        total_revenue=("total_revenue", "sum")
    )


def sales_by_status():
    df = load_orders()

    if df.empty:
        return pd.DataFrame(
            columns=["status", "total_orders"]
        )

    return df.groupby("status").size().reset_index(
        name="total_orders"
    )


def sales_by_payment():
    df = load_orders()

    if df.empty:
        return pd.DataFrame(
            columns=["payment_method", "total_orders"]
        )

    return df.groupby("payment_method").size().reset_index(
        name="total_orders"
    )


def global_statistics():
    df = load_daily_counters()

    if df.empty:
        return {
            "total_orders": 0,
            "total_revenue": 0,
            "average_order": 0,
            "total_stores": 0
        }

    total_orders = int(df["total_orders"].sum())
    total_revenue = float(df["total_revenue"].sum())

    return {
        "total_orders": total_orders,
        "total_revenue": round(total_revenue, 2),
        "average_order": (
            round(total_revenue / total_orders, 2)
            if total_orders > 0 else 0
        ),
        "total_stores": int(df["store_id"].nunique())
    }

