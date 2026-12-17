
from datetime import date, timedelta
from backend.db import shutdown_db

from fastapi import FastAPI, HTTPException, Query

from backend.analytics import (
    global_statistics,
    sales_by_store,
    sales_by_day,
    sales_by_status,
    sales_by_payment,
    get_stores,
    get_filtered_orders
)

app = FastAPI(
    title="P36 - Analyse des ventes multi-magasins",
    description="API d'analyse des commandes et ventes",
    version="1.0.0"
)

@app.on_event("shutdown")
def shutdown_event():
    shutdown_db()

@app.get("/")
def home():
    return {
        "message": "API P36 fonctionne correctement"
    }


@app.get("/statistics")
def statistics():
    return global_statistics()


@app.get("/sales/stores")
def stores_sales():
    return sales_by_store().to_dict(orient="records")


@app.get("/sales/days")
def days_sales():
    return sales_by_day().to_dict(orient="records")


@app.get("/sales/status")
def status_sales():
    return sales_by_status().to_dict(orient="records")


@app.get("/sales/payment")
def payment_sales():
    return sales_by_payment().to_dict(orient="records")


@app.get("/stores")
def stores_list():
    return get_stores()


@app.get("/orders")
def orders_history(
    store_id: str | None = None,
    start_date: date = Query(...),
    end_date: date = Query(...)
):
    try:
        orders = get_filtered_orders(
            store_id=store_id,
            start_date=start_date,
            end_date=end_date
        )

        records = orders.to_dict(orient="records")

        for order in records:
            value = order.get("order_date")

            if hasattr(value, "days_from_epoch"):
                order["order_date"] = (
                    date(1970, 1, 1) + timedelta(days=value.days_from_epoch)
                ).isoformat()

        return records

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )
