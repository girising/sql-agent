"""Tests for database setup and querying — no API key required."""
import os
import sqlite3
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))


@pytest.fixture
def db_conn(tmp_path, monkeypatch):
    """Temporary in-memory database with schema and dummy data loaded."""
    import database as db_module

    db_file = str(tmp_path / "test.db")
    monkeypatch.setattr(db_module, "DB_PATH", db_file)

    conn = db_module.get_connection()
    db_module.setup_schema(conn)
    db_module.load_dummy_data(conn)
    yield conn
    conn.close()


# ---------------------------------------------------------------------------
# Schema tests
# ---------------------------------------------------------------------------

def test_all_tables_exist(db_conn):
    tables = {
        row[0]
        for row in db_conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
    }
    assert {"customers", "customer_hierarchy", "products",
            "product_categories", "sales", "issues"} <= tables


def test_customers_count(db_conn):
    (count,) = db_conn.execute("SELECT COUNT(*) FROM customers").fetchone()
    assert count == 10


def test_products_count(db_conn):
    (count,) = db_conn.execute("SELECT COUNT(*) FROM products").fetchone()
    assert count == 10


def test_sales_count(db_conn):
    (count,) = db_conn.execute("SELECT COUNT(*) FROM sales").fetchone()
    assert count == 13


def test_issues_count(db_conn):
    (count,) = db_conn.execute("SELECT COUNT(*) FROM issues").fetchone()
    assert count == 10


# ---------------------------------------------------------------------------
# Business-rule query tests
# ---------------------------------------------------------------------------

def test_active_customers(db_conn):
    """Customers with an order in the last 30 days — expect 5."""
    (count,) = db_conn.execute("""
        SELECT COUNT(DISTINCT c.customer_id)
        FROM customers c
        WHERE EXISTS (
            SELECT 1 FROM sales s
            WHERE s.customer_id = c.customer_id
            AND s.sale_date >= DATE('now', '-30 days')
        )
    """).fetchone()
    assert count == 5


def test_inactive_customers(db_conn):
    """Customers with no order in the last 30 days — expect 5."""
    (count,) = db_conn.execute("""
        SELECT COUNT(DISTINCT c.customer_id)
        FROM customers c
        WHERE NOT EXISTS (
            SELECT 1 FROM sales s
            WHERE s.customer_id = c.customer_id
            AND s.sale_date >= DATE('now', '-30 days')
        )
    """).fetchone()
    assert count == 5


def test_open_issues(db_conn):
    """Issues where resolution_date IS NULL — expect 4."""
    (count,) = db_conn.execute(
        "SELECT COUNT(*) FROM issues WHERE resolution_date IS NULL"
    ).fetchone()
    assert count == 4


def test_closed_issues(db_conn):
    """Issues where resolution_date IS NOT NULL — expect 6."""
    (count,) = db_conn.execute(
        "SELECT COUNT(*) FROM issues WHERE resolution_date IS NOT NULL"
    ).fetchone()
    assert count == 6


def test_customer_hierarchy_levels(db_conn):
    levels = {
        row[0]
        for row in db_conn.execute("SELECT level FROM customer_hierarchy")
    }
    assert levels == {"platinum", "gold", "silver", "bronze"}


def test_product_categories_hierarchy(db_conn):
    """Top-level categories have no parent — expect 3."""
    (count,) = db_conn.execute(
        "SELECT COUNT(*) FROM product_categories WHERE parent_category_id IS NULL"
    ).fetchone()
    assert count == 3


def test_join_customers_to_sales(db_conn):
    """Every sale references a valid customer."""
    (orphans,) = db_conn.execute("""
        SELECT COUNT(*) FROM sales s
        LEFT JOIN customers c ON s.customer_id = c.customer_id
        WHERE c.customer_id IS NULL
    """).fetchone()
    assert orphans == 0


def test_join_sales_to_products(db_conn):
    """Every sale references a valid product."""
    (orphans,) = db_conn.execute("""
        SELECT COUNT(*) FROM sales s
        LEFT JOIN products p ON s.product_id = p.product_id
        WHERE p.product_id IS NULL
    """).fetchone()
    assert orphans == 0


def test_top_product_by_revenue(db_conn):
    row = db_conn.execute("""
        SELECT p.name, SUM(s.amount) AS revenue
        FROM sales s
        JOIN products p ON s.product_id = p.product_id
        GROUP BY p.product_id
        ORDER BY revenue DESC
        LIMIT 1
    """).fetchone()
    assert 'MacBook Pro' in row[0]
