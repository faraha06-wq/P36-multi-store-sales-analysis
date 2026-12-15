
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from backend.db import connect_db, close_db, OrderItem

session = connect_db()

try:
    store_id = session.execute(
        "SELECT store_id FROM stores LIMIT 1"
    ).one().store_id

    order_id = uuid.uuid4()
    order_datetime = datetime.now(timezone.utc)
    order_date = order_datetime.date()

    items = [
        OrderItem(
            "Laptop",
            "Informatique",
            1,
            Decimal("6500.00")
        )
    ]

    insert_order = session.prepare("""
        INSERT INTO orders_by_store_day (
            store_id, order_date, order_ts, order_id,
            customer_id, payment_method, status,
            total_amount, items
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """)

    insert_id = session.prepare("""
        INSERT INTO orders_by_id (
            order_id, order_date, order_ts, store_id
        ) VALUES (?, ?, ?, ?)
    """)

    session.execute(insert_order, (
        store_id, order_date, order_datetime, order_id,
        "TEST001", "CASH", "COMPLETED",
        Decimal("6500.00"), items
    ))

    session.execute(insert_id, (
        order_id, order_date, order_datetime, store_id
    ))

    print("Test commande: OK")
    print("Order ID:", order_id)

finally:
    close_db()

