
from datetime import date, timedelta

from backend.db import connect_db, shutdown_db


DAYS_BACK = 366


def populate_counters():
    session = connect_db()

    try:
        existing = session.execute(
            "SELECT store_id FROM sales_counters_by_store LIMIT 1"
        ).one()

        if existing:
            raise RuntimeError(
                "Les counters contiennent déjà des données. "
                "Arrêt pour éviter les doublons."
            )

        stores = session.execute(
            "SELECT store_id FROM stores"
        ).all()

        orders_query = session.prepare("""
            SELECT status, total_amount
            FROM orders_by_store_day
            WHERE store_id = ? AND order_date = ?
        """)

        update_query = session.prepare("""
            UPDATE sales_counters_by_store
            SET orders_count = orders_count + ?,
                revenue_cents = revenue_cents + ?
            WHERE store_id = ? AND order_date = ?
        """)

        today = date.today()
        total_partitions = 0
        total_orders = 0

        for store in stores:
            current_date = today - timedelta(days=DAYS_BACK)

            while current_date <= today:
                rows = session.execute(
                    orders_query,
                    (store.store_id, current_date)
                )

                orders_count = 0
                revenue_cents = 0

                for row in rows:
                    orders_count += 1

                    if row.status == "COMPLETED":
                        revenue_cents += int(
                            row.total_amount * 100
                        )

                if orders_count > 0:
                    session.execute(
                        update_query,
                        (
                            orders_count,
                            revenue_cents,
                            store.store_id,
                            current_date
                        )
                    )

                    total_partitions += 1
                    total_orders += orders_count

                current_date += timedelta(days=1)

        print("Counters remplis avec succès.")
        print("Nombre de partitions:", total_partitions)
        print("Nombre de commandes traitées:", total_orders)

    finally:
        shutdown_db()


if __name__ == "__main__":
    populate_counters()
