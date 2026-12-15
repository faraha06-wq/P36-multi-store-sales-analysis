
from datetime import date, timedelta

import pandas as pd

from backend.db import connect_db, close_db


def load_orders():
    session = connect_db()

    try:
        rows = session.execute(
            "SELECT store_id, order_date, status, total_amount, payment_method "
            "FROM orders_by_store_day"
        )

        data = []

        for row in rows:
            data.append({
                "store_id": row.store_id,
                "order_date": str(row.order_date),
                "status": row.status,
                "total_amount": float(row.total_amount),
                "payment_method": row.payment_method
            })

        return pd.DataFrame(data)

    finally:
        close_db()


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


def get_filtered_orders(store_id=None, start_date=None, end_date=None):
    if start_date is None:
        start_date = date.today() - timedelta(days=365)

    if end_date is None:
        end_date = date.today()

    if start_date > end_date:
        raise ValueError("La date de début doit précéder la date de fin.")

    session = connect_db()

    try:
        stores = (
            [store_id]
            if store_id
            else [row["store_id"] for row in get_stores_with_session(session)]
        )

        query = session.prepare("""
            SELECT store_id, order_date, order_ts, order_id,
                   customer_id, status, total_amount, payment_method
            FROM orders_by_store_day
            WHERE store_id = ? AND order_date = ?
        """)

        data = []
        current_date = start_date

        while current_date <= end_date:
            for current_store in stores:
                rows = session.execute(query, (current_store, current_date))

                for row in rows:
                    data.append({
                        "store_id": row.store_id,
                        "order_date": row.order_date,
                        "order_ts": row.order_ts,
                        "order_id": str(row.order_id),
                        "customer_id": row.customer_id,
                        "status": row.status,
                        "total_amount": float(row.total_amount),
                        "payment_method": row.payment_method
                    })

            current_date += timedelta(days=1)

        df = pd.DataFrame(data)

        if not df.empty:
            df = df.sort_values(
                "order_ts",
                ascending=False
            ).reset_index(drop=True)

        return df

    finally:
        close_db()


def get_stores_with_session(session):
    rows = session.execute("SELECT store_id FROM stores")
    return [row for row in rows]


def sales_by_store():
    df = load_orders()

    return df.groupby("store_id").agg(
        total_orders=("store_id", "count"),
        total_revenue=("total_amount", "sum")
    ).reset_index()


def sales_by_day():
    df = load_orders()

    return df.groupby("order_date").agg(
        total_orders=("store_id", "count"),
        total_revenue=("total_amount", "sum")
    ).reset_index()


def sales_by_status():
    df = load_orders()

    return df.groupby("status").size().reset_index(
        name="total_orders"
    )


def sales_by_payment():
    df = load_orders()

    return df.groupby("payment_method").size().reset_index(
        name="total_orders"
    )


def global_statistics():
    df = load_orders()

    return {
        "total_orders": len(df),
        "total_revenue": round(df["total_amount"].sum(), 2),
        "average_order": round(df["total_amount"].mean(), 2),
        "total_stores": df["store_id"].nunique()
    }

