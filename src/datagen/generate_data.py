"""Generate synthetic e-commerce data as parquet files for the dbt project."""

import os
import random
from datetime import datetime, timedelta
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
from faker import Faker

fake = Faker()
Faker.seed(42)
random.seed(42)

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "dbt_project" / "data"

# --- Configuration ---
NUM_CUSTOMERS = 1000
NUM_PRODUCTS = 100
NUM_ORDERS = 10000
NUM_ORDER_ITEMS = 30000

# Data quality issue rates
NULL_RATE = 0.02  # 2% nulls in optional fields
DUPE_CUSTOMER_RATE = 0.005  # 0.5% duplicate customer rows


def generate_customers() -> pa.Table:
    """Generate customer records with some intentional quality issues."""
    rows = []
    for i in range(1, NUM_CUSTOMERS + 1):
        row = {
            "customer_id": i,
            "first_name": fake.first_name(),
            "last_name": fake.last_name(),
            "email": fake.email(),
            "created_at": fake.date_time_between(
                start_date=datetime(2022, 1, 1), end_date=datetime(2024, 12, 31)
            ).isoformat(),
            "country": fake.country_code() if random.random() > NULL_RATE else None,
        }
        rows.append(row)

    # Inject duplicate rows (same customer_id, slightly different data)
    num_dupes = int(NUM_CUSTOMERS * DUPE_CUSTOMER_RATE)
    for _ in range(num_dupes):
        original = random.choice(rows)
        dupe = original.copy()
        dupe["email"] = fake.email()  # different email, same id
        rows.append(dupe)

    return pa.table(
        {
            "customer_id": pa.array([r["customer_id"] for r in rows], type=pa.int64()),
            "first_name": pa.array([r["first_name"] for r in rows], type=pa.string()),
            "last_name": pa.array([r["last_name"] for r in rows], type=pa.string()),
            "email": pa.array([r["email"] for r in rows], type=pa.string()),
            "created_at": pa.array(
                [r["created_at"] for r in rows], type=pa.string()
            ),
            "country": pa.array([r["country"] for r in rows], type=pa.string()),
        }
    )


def generate_products() -> pa.Table:
    """Generate product catalog."""
    categories = [
        "Electronics",
        "Clothing",
        "Home & Garden",
        "Sports",
        "Books",
        "Toys",
        "Food & Beverage",
        "Health & Beauty",
    ]
    rows = []
    for i in range(1, NUM_PRODUCTS + 1):
        rows.append(
            {
                "product_id": i,
                "product_name": fake.catch_phrase(),
                "category": random.choice(categories),
                "price": round(random.uniform(5.0, 500.0), 2),
                "created_at": fake.date_time_between(
                    start_date=datetime(2022, 1, 1), end_date=datetime(2023, 6, 30)
                ).isoformat(),
            }
        )

    return pa.table(
        {
            "product_id": pa.array(
                [r["product_id"] for r in rows], type=pa.int64()
            ),
            "product_name": pa.array(
                [r["product_name"] for r in rows], type=pa.string()
            ),
            "category": pa.array([r["category"] for r in rows], type=pa.string()),
            "price": pa.array([r["price"] for r in rows], type=pa.float64()),
            "created_at": pa.array(
                [r["created_at"] for r in rows], type=pa.string()
            ),
        }
    )


def generate_orders() -> pa.Table:
    """Generate order records. Some orders have null customer_id (quality issue)."""
    statuses = ["completed", "shipped", "pending", "cancelled", "returned"]
    status_weights = [0.5, 0.2, 0.15, 0.1, 0.05]

    rows = []
    base_date = datetime(2023, 1, 1)
    for i in range(1, NUM_ORDERS + 1):
        customer_id = random.randint(1, NUM_CUSTOMERS)
        # Inject null customer_ids
        if random.random() < NULL_RATE:
            customer_id = None

        order_date = base_date + timedelta(
            days=random.randint(0, 730), seconds=random.randint(0, 86400)
        )
        rows.append(
            {
                "order_id": i,
                "customer_id": customer_id,
                "order_date": order_date.isoformat(),
                "status": random.choices(statuses, weights=status_weights, k=1)[0],
                "total_amount": None,  # will be computed from items
            }
        )

    return pa.table(
        {
            "order_id": pa.array([r["order_id"] for r in rows], type=pa.int64()),
            "customer_id": pa.array(
                [r["customer_id"] for r in rows], type=pa.int64()
            ),
            "order_date": pa.array(
                [r["order_date"] for r in rows], type=pa.string()
            ),
            "status": pa.array([r["status"] for r in rows], type=pa.string()),
            "total_amount": pa.array(
                [r["total_amount"] for r in rows], type=pa.float64()
            ),
        }
    )


def generate_order_items(products_table: pa.Table) -> pa.Table:
    """Generate order line items linking orders to products."""
    prices = products_table.column("price").to_pylist()

    rows = []
    item_id = 1
    # Distribute items across orders (avg ~3 items per order)
    for order_id in range(1, NUM_ORDERS + 1):
        num_items = random.choices([1, 2, 3, 4, 5], weights=[0.2, 0.3, 0.25, 0.15, 0.1], k=1)[0]
        for _ in range(num_items):
            if item_id > NUM_ORDER_ITEMS:
                break
            product_id = random.randint(1, NUM_PRODUCTS)
            quantity = random.randint(1, 5)
            unit_price = prices[product_id - 1]
            rows.append(
                {
                    "order_item_id": item_id,
                    "order_id": order_id,
                    "product_id": product_id,
                    "quantity": quantity,
                    "unit_price": unit_price,
                }
            )
            item_id += 1
        if item_id > NUM_ORDER_ITEMS:
            break

    return pa.table(
        {
            "order_item_id": pa.array(
                [r["order_item_id"] for r in rows], type=pa.int64()
            ),
            "order_id": pa.array([r["order_id"] for r in rows], type=pa.int64()),
            "product_id": pa.array(
                [r["product_id"] for r in rows], type=pa.int64()
            ),
            "quantity": pa.array([r["quantity"] for r in rows], type=pa.int64()),
            "unit_price": pa.array(
                [r["unit_price"] for r in rows], type=pa.float64()
            ),
        }
    )


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Generating customers...")
    customers = generate_customers()
    pq.write_table(customers, OUTPUT_DIR / "customers.parquet")
    print(f"  -> {customers.num_rows} rows (includes dupes)")

    print("Generating products...")
    products = generate_products()
    pq.write_table(products, OUTPUT_DIR / "products.parquet")
    print(f"  -> {products.num_rows} rows")

    print("Generating orders...")
    orders = generate_orders()
    pq.write_table(orders, OUTPUT_DIR / "orders.parquet")
    print(f"  -> {orders.num_rows} rows (some null customer_ids)")

    print("Generating order_items...")
    order_items = generate_order_items(products)
    pq.write_table(order_items, OUTPUT_DIR / "order_items.parquet")
    print(f"  -> {order_items.num_rows} rows")

    print(f"\nAll parquet files written to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
