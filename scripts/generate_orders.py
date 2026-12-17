
import random
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from backend.db import connect_db, shutdown_db, OrderItem
from backend.seed_data import generate_items, PAYMENT_METHODS, ORDER_STATUSES

NUMBER_OF_ORDERS = 4999


def generate_orders():
    session = connect_db()

    try:
        stores = session.execute(
            "SELECT store_id FROM stores"
        ).all()

        if not stores:
            raise ValueError("Aucun magasin trouve dans Cassandra")
        check_query = session.prepare("""
            SELECT order_date
            FROM sales_counters_by_store
            WHERE store_id = ?
            LIMIT 1
        """)

        for store in stores:
            existing = session.execute(
                check_query,
                (store.store_id,)
            ).one()

            if existing:
                raise RuntimeError(
                    "Des commandes existent deja. Generation annulee."
                )
        insert_by_store = session.prepare("""
            INSERT INTO orders_by_store_day (
                store_id, order_date, order_ts, order_id,
                customer_id, payment_method, status,
                total_amount, items
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """)

        insert_by_id = session.prepare("""
            INSERT INTO orders_by_id (
                order_id, order_date, order_ts, store_id
            ) VALUES (?, ?, ?, ?)
        """)

        count = 0

        for _ in range(NUMBER_OF_ORDERS):
            store_id = random.choice(stores).store_id
            order_id = uuid.uuid4()

            order_datetime = datetime.now(timezone.utc) - timedelta(
                days=random.randint(0, 365),
                minutes=random.randint(0, 1440)
            )

            order_date = order_datetime.date()
            generated_items = generate_items()

            cassandra_items = []
            total_amount = Decimal("0.00")

            for item in generated_items:
                unit_price = Decimal(str(item["unit_price"]))
                quantity = item["quantity"]

                cassandra_items.append(
                    OrderItem(
                        item["product"],
                        item["category"],
                        quantity,
                        unit_price
                    )
                )

                total_amount += unit_price * quantity

            customer_id = f"CUST{random.randint(1, 1000):04d}"
            payment_method = random.choice(PAYMENT_METHODS)
            status = random.choice(ORDER_STATUSES)

            session.execute(insert_by_store, (
                store_id,
                order_date,
                order_datetime,
                order_id,
                customer_id,
                payment_method,
                status,
                total_amount,
                cassandra_items
            ))

            session.execute(insert_by_id, (
                order_id,
                order_date,
                order_datetime,
                store_id
            ))

            count += 1

            if count % 500 == 0:
                print(f"{count} commandes inserees")

        print(f"Total: {count} commandes inserees avec succes")

    finally:
        shutdown_db()


if __name__ == "__main__":
    generate_orders()

