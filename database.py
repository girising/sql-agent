"""SQLite database setup and dummy data loading."""
import os
import sqlite3
from datetime import datetime, timedelta

DB_PATH = os.path.join("data", "sales.db")


def get_connection() -> sqlite3.Connection:
    os.makedirs("data", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def setup_schema(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS customer_hierarchy (
            hierarchy_id  INTEGER PRIMARY KEY,
            level         TEXT    NOT NULL,
            parent_id     INTEGER REFERENCES customer_hierarchy(hierarchy_id),
            description   TEXT
        );

        CREATE TABLE IF NOT EXISTS customers (
            customer_id   INTEGER PRIMARY KEY,
            name          TEXT    NOT NULL,
            email         TEXT    UNIQUE NOT NULL,
            hierarchy_id  INTEGER REFERENCES customer_hierarchy(hierarchy_id),
            created_at    TEXT    NOT NULL
        );

        CREATE TABLE IF NOT EXISTS product_categories (
            category_id         INTEGER PRIMARY KEY,
            name                TEXT    NOT NULL,
            parent_category_id  INTEGER REFERENCES product_categories(category_id)
        );

        CREATE TABLE IF NOT EXISTS products (
            product_id   INTEGER PRIMARY KEY,
            name         TEXT    NOT NULL,
            category_id  INTEGER REFERENCES product_categories(category_id),
            price        REAL    NOT NULL,
            sku          TEXT    UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS sales (
            sale_id      INTEGER PRIMARY KEY,
            customer_id  INTEGER REFERENCES customers(customer_id),
            product_id   INTEGER REFERENCES products(product_id),
            quantity     INTEGER NOT NULL,
            sale_date    TEXT    NOT NULL,
            amount       REAL    NOT NULL
        );

        CREATE TABLE IF NOT EXISTS issues (
            issue_id         INTEGER PRIMARY KEY,
            customer_id      INTEGER REFERENCES customers(customer_id),
            title            TEXT    NOT NULL,
            description      TEXT,
            created_date     TEXT    NOT NULL,
            resolution_date  TEXT            -- NULL = open, NOT NULL = closed
        );
    """)
    conn.commit()


def load_dummy_data(conn: sqlite3.Connection) -> None:
    today = datetime.now().date()
    recent  = (today - timedelta(days=10)).isoformat()
    recent2 = (today - timedelta(days=20)).isoformat()
    old     = (today - timedelta(days=60)).isoformat()
    old2    = (today - timedelta(days=95)).isoformat()

    conn.executemany(
        "INSERT OR IGNORE INTO customer_hierarchy VALUES (?,?,?,?)",
        [
            (1, "platinum", None, "Top tier — highest lifetime value"),
            (2, "gold",     1,    "High-value customers"),
            (3, "silver",   2,    "Mid-tier customers"),
            (4, "bronze",   3,    "Entry-level customers"),
        ],
    )

    conn.executemany(
        "INSERT OR IGNORE INTO customers VALUES (?,?,?,?,?)",
        [
            (1,  "Alice Johnson",  "alice@example.com",   1, "2020-01-15"),
            (2,  "Bob Smith",      "bob@example.com",     2, "2020-03-22"),
            (3,  "Carol White",    "carol@example.com",   3, "2021-06-10"),
            (4,  "David Brown",    "david@example.com",   4, "2021-09-05"),
            (5,  "Eve Davis",      "eve@example.com",     2, "2022-01-20"),
            (6,  "Frank Wilson",   "frank@example.com",   3, "2022-04-15"),
            (7,  "Grace Lee",      "grace@example.com",   1, "2022-07-30"),
            (8,  "Henry Taylor",   "henry@example.com",   4, "2023-02-14"),
            (9,  "Iris Martinez",  "iris@example.com",    2, "2023-05-01"),
            (10, "Jack Anderson",  "jack@example.com",    3, "2023-08-20"),
        ],
    )

    conn.executemany(
        "INSERT OR IGNORE INTO product_categories VALUES (?,?,?)",
        [
            (1, "Electronics",      None),
            (2, "Clothing",         None),
            (3, "Food & Beverages", None),
            (4, "Laptops",          1),
            (5, "Smartphones",      1),
            (6, "Men's Wear",       2),
            (7, "Women's Wear",     2),
            (8, "Beverages",        3),
            (9, "Snacks",           3),
        ],
    )

    conn.executemany(
        "INSERT OR IGNORE INTO products VALUES (?,?,?,?,?)",
        [
            (1,  'MacBook Pro 14"',    4, 1999.99, "LAPTOP-001"),
            (2,  "Dell XPS 15",        4, 1599.99, "LAPTOP-002"),
            (3,  "iPhone 15 Pro",      5, 1099.99, "PHONE-001"),
            (4,  "Samsung Galaxy S24", 5,  899.99, "PHONE-002"),
            (5,  "Men's Jacket",       6,   89.99, "CLOTH-001"),
            (6,  "Women's Dress",      7,   69.99, "CLOTH-002"),
            (7,  "Coca-Cola 24-pack",  8,   12.99, "BEV-001"),
            (8,  "Orange Juice 6-pack",8,    8.99, "BEV-002"),
            (9,  "Chips Variety Pack", 9,   15.99, "SNACK-001"),
            (10, "Protein Bar Box",    9,   24.99, "SNACK-002"),
        ],
    )

    conn.executemany(
        "INSERT OR IGNORE INTO sales VALUES (?,?,?,?,?,?)",
        [
            # Active customers (order within last 30 days): IDs 1, 2, 3, 5, 7
            (1,  1,  1,  1, recent,  1999.99),
            (2,  2,  3,  1, recent,  1099.99),
            (3,  3,  7,  2, recent2,   25.98),
            (4,  5,  9,  3, recent,    47.97),
            (5,  7,  2,  1, recent2, 1599.99),
            # Inactive customers (last order > 30 days ago): IDs 4, 6, 8, 9, 10
            (6,  4,  5,  2, old,      179.98),
            (7,  6,  6,  1, old2,      69.99),
            (8,  8,  10, 2, old,       49.98),
            (9,  9,  4,  1, old2,     899.99),
            (10, 10, 8,  3, old,       26.97),
            # Older orders for active customers (historical)
            (11, 1,  3,  1, old,     1099.99),
            (12, 2,  5,  1, old2,      89.99),
            (13, 7,  1,  1, old2,    1999.99),
        ],
    )

    conn.executemany(
        "INSERT OR IGNORE INTO issues VALUES (?,?,?,?,?,?)",
        [
            (1,  1,  "Product not delivered",    "Order placed but never arrived",        "2026-01-10", "2026-01-15"),
            (2,  2,  "Wrong item shipped",        "Received wrong colour variant",         "2026-01-20", "2026-01-25"),
            (3,  3,  "Billing discrepancy",       "Charged twice for the same order",      "2026-02-01", None),
            (4,  4,  "Login issues",              "Cannot access account portal",          "2026-02-10", "2026-02-12"),
            (5,  5,  "Defective laptop screen",   "Screen flickering since day one",       "2026-02-15", None),
            (6,  6,  "Return request",            "Item does not fit as described",        "2026-03-01", "2026-03-05"),
            (7,  7,  "Delayed shipment",          "Order delayed by two weeks",            "2026-03-10", "2026-03-20"),
            (8,  8,  "App crashes on launch",     "Mobile app force-closes immediately",   "2026-03-15", None),
            (9,  9,  "Coupon code rejected",      "Valid discount code not applied",       "2026-04-01", "2026-04-02"),
            (10, 10, "Inventory discrepancy",     "Item shown in-stock but unavailable",   "2026-04-10", None),
        ],
    )

    conn.commit()
