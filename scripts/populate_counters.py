
from backend.analytics import load_orders
from backend.db import connect_db, close_db


df = load_orders()

if df.empty:
    print("Aucune commande trouvee.")
    exit()

df["revenue_cents"] = (
    df["total_amount"] * 100
).round().astype("int64")

grouped = df.groupby(
    ["store_id", "order_date"]
).agg(
    orders_count=("store_id", "size"),
    revenue_cents=("revenue_cents", "sum")
).reset_index()

session = connect_db()

try:
    existing = session.execute(
        "SELECT store_id, order_date "
        "FROM sales_counters_by_store LIMIT 1"
    ).one()

    if existing:
        print("Counters deja remplis. Operation annulee.")
        exit()

    query = session.prepare(
        "UPDATE sales_counters_by_store "
        "SET orders_count = orders_count + ?, "
        "revenue_cents = revenue_cents + ? "
        "WHERE store_id = ? AND order_date = ?"
    )

    for row in grouped.itertuples(index=False):
        session.execute(
            query,
            (
                int(row.orders_count),
                int(row.revenue_cents),
                row.store_id,
                row.order_date
            )
        )

    print("Counters remplis avec succes.")
    print("Nombre de partitions:", len(grouped))

finally:
    close_db()
