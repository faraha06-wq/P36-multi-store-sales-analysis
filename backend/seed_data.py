
import random

PRODUCTS = [
    {"product": "Laptop", "category": "Informatique", "unit_price": 6500.00},
    {"product": "Smartphone", "category": "Telephonie", "unit_price": 3200.00},
    {"product": "Clavier", "category": "Accessoires", "unit_price": 250.00},
    {"product": "Souris", "category": "Accessoires", "unit_price": 120.00},
    {"product": "Ecran", "category": "Informatique", "unit_price": 1800.00},
    {"product": "Casque", "category": "Audio", "unit_price": 450.00},
    {"product": "Imprimante", "category": "Bureautique", "unit_price": 1400.00},
    {"product": "Tablette", "category": "Informatique", "unit_price": 2800.00},
    {"product": "Disque SSD", "category": "Stockage", "unit_price": 850.00},
    {"product": "Chargeur", "category": "Accessoires", "unit_price": 150.00}
]

PAYMENT_METHODS = [
    "CASH",
    "CARD",
    "TRANSFER"
]

ORDER_STATUSES = [
    "COMPLETED",
    "PENDING",
    "CANCELLED"
]


def generate_items():
    items = []

    for _ in range(random.randint(1, 5)):
        product = random.choice(PRODUCTS)
        quantity = random.randint(1, 4)

        items.append({
            "product": product["product"],
            "category": product["category"],
            "quantity": quantity,
            "unit_price": product["unit_price"]
        })

    return items
