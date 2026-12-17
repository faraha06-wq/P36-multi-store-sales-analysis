
from contextlib import asynccontextmanager
from datetime import date, datetime, timezone, timedelta
from decimal import Decimal
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from backend.db import connect_db, shutdown_db, OrderItem
from backend.analytics import (
    global_statistics,
    sales_by_store,
    sales_by_store_period,
    sales_by_day,
    sales_by_status,
    sales_by_payment,
    get_stores,
    get_filtered_orders
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    shutdown_db()


app = FastAPI(
    title="P36 - Analyse des ventes multi-magasins",
    description="API d'analyse et de gestion des commandes",
    version="2.0.0",
    lifespan=lifespan
)


class ItemInput(BaseModel):
    product: str
    category: str
    quantity: int = Field(gt=0)
    unit_price: Decimal = Field(gt=0)


class OrderInput(BaseModel):
    store_id: str
    customer_id: str
    payment_method: str
    status: str
    order_datetime: datetime | None = None
    items: list[ItemInput] = Field(min_length=1)


@app.get("/")
def home():
    return {
        "message": "API P36 fonctionne correctement",
        "version": "2.0.0"
    }


@app.get("/statistics")
def statistics():
    return global_statistics()


@app.get("/sales/stores")
def stores_sales():
    return sales_by_store().to_dict(orient="records")


@app.get("/sales/stores/period")
def stores_sales_period(
    start_date: date = Query(...),
    end_date: date = Query(...)
):
    if start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="La date de début doit précéder la date de fin."
        )

    return sales_by_store_period(
        start_date,
        end_date
    ).to_dict(orient="records")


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


@app.post("/orders", status_code=201)
def create_order(order: OrderInput):
    allowed_statuses = {
        "COMPLETED",
        "PENDING",
        "CANCELLED"
    }

    allowed_payments = {
        "CASH",
        "CARD",
        "TRANSFER"
    }

    if order.status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="Statut de commande invalide."
        )

    if order.payment_method not in allowed_payments:
        raise HTTPException(
            status_code=400,
            detail="Mode de paiement invalide."
        )

    session = connect_db()

    try:
        store = session.execute(
            "SELECT store_id FROM stores WHERE store_id = %s",
            (order.store_id,)
        ).one()

        if store is None:
            raise HTTPException(
                status_code=404,
                detail="Magasin introuvable."
            )

        order_id = uuid4()
        order_datetime = order.order_datetime or datetime.now(timezone.utc)

        if order_datetime.tzinfo is None:
            order_datetime = order_datetime.replace(tzinfo=timezone.utc)

        order_date = order_datetime.date()

        cassandra_items = []
        total_amount = Decimal("0.00")

        for item in order.items:
            unit_price = Decimal(str(item.unit_price))

            cassandra_items.append(
                OrderItem(
                    item.product,
                    item.category,
                    item.quantity,
                    unit_price
                )
            )

            total_amount += unit_price * item.quantity

        session.execute("""
            INSERT INTO orders_by_store_day (
                store_id, order_date, order_ts, order_id,
                customer_id, payment_method, status,
                total_amount, items
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            order.store_id,
            order_date,
            order_datetime,
            order_id,
            order.customer_id,
            order.payment_method,
            order.status,
            total_amount,
            cassandra_items
        ))

        session.execute("""
            INSERT INTO orders_by_id (
                order_id, order_date, order_ts, store_id
            ) VALUES (%s, %s, %s, %s)
        """, (
            order_id,
            order_date,
            order_datetime,
            order.store_id
        ))

        revenue_cents = (
            int(total_amount * 100)
            if order.status == "COMPLETED"
            else 0
        )

        session.execute("""
            UPDATE sales_counters_by_store
            SET orders_count = orders_count + %s,
                revenue_cents = revenue_cents + %s
            WHERE store_id = %s AND order_date = %s
        """, (
            1,
            revenue_cents,
            order.store_id,
            order_date
        ))

        return {
            "message": "Commande créée avec succès",
            "order_id": str(order_id),
            "store_id": order.store_id,
            "order_date": order_date.isoformat(),
            "total_amount": float(total_amount),
            "status": order.status
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors de la création: {str(error)}"
        )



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

        if "order_date" in orders.columns:
            orders = orders.copy()

            def convert_order_date(value):
                if hasattr(value, "days_from_epoch"):
                    return (
                        date(1970, 1, 1)
                        + timedelta(days=value.days_from_epoch)
                    ).isoformat()

                if hasattr(value, "isoformat"):
                    return value.isoformat()

                if value is not None:
                    return str(value)

                return None

            orders["order_date"] = orders["order_date"].apply(
                convert_order_date
            )

        records = orders.to_dict(orient="records")
        return records

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )
