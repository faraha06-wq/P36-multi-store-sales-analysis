
import os
import random
import requests

from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

from backend.seed_data import (
    generate_items,
    PAYMENT_METHODS,
    ORDER_STATUSES
)

load_dotenv()

API_URL = os.getenv(
    "API_URL",
    "http://127.0.0.1:8000"
)

NUMBER_OF_ORDERS = 5000


def generate_orders():
    try:
        response = requests.get(
            f"{API_URL}/",
            timeout=10
        )
        response.raise_for_status()

    except requests.RequestException as error:
        raise RuntimeError(
            f"API inaccessible: {error}"
        )

    stores_response = requests.get(
        f"{API_URL}/stores",
        timeout=20
    )
    stores_response.raise_for_status()

    stores = stores_response.json()

    if not stores:
        raise RuntimeError(
            "Aucun magasin disponible."
        )

    created = 0

    for index in range(NUMBER_OF_ORDERS):
        store = random.choice(stores)

        order_datetime = (
            datetime.now(timezone.utc)
            - timedelta(
                days=random.randint(0, 365),
                minutes=random.randint(0, 1440)
            )
        )

        payload = {
            "store_id": store["store_id"],
            "customer_id": f"CUST{random.randint(1, 1000):04d}",
            "payment_method": random.choice(PAYMENT_METHODS),
            "status": random.choice(ORDER_STATUSES),
            "order_datetime": order_datetime.isoformat(),
            "items": generate_items()
        }

        try:
            response = requests.post(
                f"{API_URL}/orders",
                json=payload,
                timeout=30
            )
            response.raise_for_status()

        except requests.RequestException as error:
            raise RuntimeError(
                f"Erreur à la commande {index + 1}: {error}"
            )

        created += 1

        if created % 100 == 0:
            print(
                f"{created}/{NUMBER_OF_ORDERS} commandes créées"
            )

    print(
        f"Total: {created} commandes créées avec succès."
    )


if __name__ == "__main__":
    generate_orders()

