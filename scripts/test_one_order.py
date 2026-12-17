
import os
import requests

from dotenv import load_dotenv

load_dotenv()

API_URL = os.getenv(
    "API_URL",
    "http://127.0.0.1:8000"
)


def test_one_order():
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

    payload = {
        "store_id": stores[0]["store_id"],
        "customer_id": "TEST001",
        "payment_method": "CASH",
        "status": "COMPLETED",
        "items": [
            {
                "product": "Laptop",
                "category": "Informatique",
                "quantity": 1,
                "unit_price": 6500.00
            }
        ]
    }

    response = requests.post(
        f"{API_URL}/orders",
        json=payload,
        timeout=30
    )
    response.raise_for_status()

    result = response.json()

    print("Test commande: OK")
    print("Order ID:", result["order_id"])
    print("Montant:", result["total_amount"])


if __name__ == "__main__":
    test_one_order()

