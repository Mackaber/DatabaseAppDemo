"""Seed the database with sample data (15 records per table).

Run with:
    poetry run python -m databaseappdemo.seed
"""

from datetime import datetime

from .database import SessionLocal
from .models import Customer, Order, Product


CUSTOMERS = [
    Customer(name="Alice Martin",    email="alice@example.com"),
    Customer(name="Bob Nguyen",      email="bob@example.com"),
    Customer(name="Carol Smith",     email="carol@example.com"),
    Customer(name="David Lee",       email="david@example.com"),
    Customer(name="Eva Brown",       email="eva@example.com"),
    Customer(name="Frank Torres",    email="frank@example.com"),
    Customer(name="Grace Kim",       email="grace@example.com"),
    Customer(name="Hank Wilson",     email="hank@example.com"),
    Customer(name="Isla Chen",       email="isla@example.com"),
    Customer(name="Jack Patel",      email="jack@example.com"),
    # customers 11-15 are NOT referenced by any order
    Customer(name="Karen White",     email="karen@example.com"),
    Customer(name="Leo Garcia",      email="leo@example.com"),
    Customer(name="Mia Johnson",     email="mia@example.com"),
    Customer(name="Noah Martinez",   email="noah@example.com"),
    Customer(name="Olivia Davis",    email="olivia@example.com"),
]

PRODUCTS = [
    Product(name="Laptop Pro",        price=1299.99),
    Product(name="Wireless Mouse",    price=29.99),
    Product(name="Mechanical Keyboard", price=89.99),
    Product(name="4K Monitor",        price=449.99),
    Product(name="USB-C Hub",         price=49.99),
    Product(name="Webcam HD",         price=79.99),
    Product(name="Noise-Cancel Headphones", price=199.99),
    Product(name="SSD 1TB",           price=109.99),
    Product(name="Desk Lamp",         price=39.99),
    Product(name="Ergonomic Chair",   price=349.99),
    # products 11-15 are NOT referenced by any order
    Product(name="Standing Desk",     price=599.99),
    Product(name="Cable Organiser",   price=14.99),
    Product(name="Screen Cleaner Kit", price=9.99),
    Product(name="Laptop Stand",      price=34.99),
    Product(name="Surge Protector",   price=24.99),
]

# Orders reference customer indices 0-9 and product indices 0-9 (1-based IDs 1-10).
# Several customers and products appear in multiple orders.
ORDERS_SPEC = [
    # (customer_idx, product_idx, quantity, date)
    (0,  0,  1, datetime(2025, 1, 5)),   # Alice  → Laptop Pro
    (1,  2,  2, datetime(2025, 1, 12)),  # Bob    → Mechanical Keyboard ×2
    (2,  3,  1, datetime(2025, 1, 20)),  # Carol  → 4K Monitor
    (0,  4,  3, datetime(2025, 2, 3)),   # Alice  → USB-C Hub ×3  (Alice again)
    (3,  1,  1, datetime(2025, 2, 14)),  # David  → Wireless Mouse
    (4,  6,  1, datetime(2025, 2, 28)),  # Eva    → Headphones
    (5,  7,  2, datetime(2025, 3, 8)),   # Frank  → SSD ×2
    (6,  0,  1, datetime(2025, 3, 15)),  # Grace  → Laptop Pro  (Laptop again)
    (7,  5,  1, datetime(2025, 3, 22)),  # Hank   → Webcam HD
    (1,  9,  1, datetime(2025, 4, 1)),   # Bob    → Ergonomic Chair (Bob again)
    (8,  2,  1, datetime(2025, 4, 10)),  # Isla   → Mechanical Keyboard (Keyboard again)
    (9,  8,  4, datetime(2025, 4, 18)),  # Jack   → Desk Lamp ×4
    (2,  1,  2, datetime(2025, 5, 2)),   # Carol  → Wireless Mouse ×2 (Carol again)
    (3,  6,  1, datetime(2025, 5, 20)),  # David  → Headphones (David again)
    (5,  3,  1, datetime(2025, 6, 1)),   # Frank  → 4K Monitor (Frank again)
]


def seed(clear: bool = True) -> None:
    session = SessionLocal()
    try:
        if clear:
            session.query(Order).delete()
            session.query(Product).delete()
            session.query(Customer).delete()
            session.commit()

        session.add_all(CUSTOMERS)
        session.flush()  # populate auto-generated IDs

        session.add_all(PRODUCTS)
        session.flush()

        orders = [
            Order(
                customer_id=CUSTOMERS[c].id,
                product_id=PRODUCTS[p].id,
                quantity=qty,
                date=date,
            )
            for c, p, qty, date in ORDERS_SPEC
        ]
        session.add_all(orders)
        session.commit()

        print(f"Seeded {len(CUSTOMERS)} customers, {len(PRODUCTS)} products, {len(orders)} orders.")
        print("Customers with NO orders:", [c.name for c in CUSTOMERS[10:]])
        print("Products  with NO orders:", [p.name for p in PRODUCTS[10:]])
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    seed()
