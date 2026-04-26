"""Tests for agent tool execution — no API key required."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    """Each test gets a fresh database and chroma store."""
    import database as db_module
    import vector_store as vs_module

    db_file = str(tmp_path / "test.db")
    chroma_dir = str(tmp_path / "chroma")

    monkeypatch.setattr(db_module, "DB_PATH", db_file)
    monkeypatch.setattr(vs_module, "CHROMA_PATH", chroma_dir)

    conn = db_module.get_connection()
    db_module.setup_schema(conn)
    db_module.load_dummy_data(conn)
    conn.close()

    vs_module.setup_vector_stores()


# ---------------------------------------------------------------------------
# execute_sql tool
# ---------------------------------------------------------------------------

def test_execute_sql_returns_table(monkeypatch):
    from agent import _run_tool
    result = _run_tool("execute_sql", {"sql": "SELECT name FROM customers ORDER BY customer_id LIMIT 3"})
    assert "Alice" in result
    assert "Bob" in result


def test_execute_sql_no_rows(monkeypatch):
    from agent import _run_tool
    result = _run_tool("execute_sql", {"sql": "SELECT * FROM customers WHERE customer_id = 9999"})
    assert "no rows" in result.lower()


def test_execute_sql_rejects_non_select():
    from agent import _run_tool
    result = _run_tool("execute_sql", {"sql": "DROP TABLE customers"})
    assert "only SELECT" in result


def test_execute_sql_rejects_insert():
    from agent import _run_tool
    result = _run_tool("execute_sql", {"sql": "INSERT INTO customers VALUES (99,'X','x@x.com',1,'2026-01-01')"})
    assert "only SELECT" in result


def test_execute_sql_handles_syntax_error():
    from agent import _run_tool
    result = _run_tool("execute_sql", {"sql": "SELECT * FORM customers"})
    assert "SQL error" in result


def test_execute_sql_active_customers():
    from agent import _run_tool
    result = _run_tool("execute_sql", {"sql": """
        SELECT COUNT(*) AS active_count
        FROM customers c
        WHERE EXISTS (
            SELECT 1 FROM sales s
            WHERE s.customer_id = c.customer_id
            AND s.sale_date >= DATE('now', '-30 days')
        )
    """})
    assert "5" in result


def test_execute_sql_open_issues():
    from agent import _run_tool
    result = _run_tool("execute_sql", {"sql": "SELECT COUNT(*) FROM issues WHERE resolution_date IS NULL"})
    assert "4" in result


# ---------------------------------------------------------------------------
# search_schema tool
# ---------------------------------------------------------------------------

def test_search_schema_returns_results():
    from agent import _run_tool
    result = _run_tool("search_schema", {"query": "customers table columns"})
    assert len(result) > 0
    assert "customer" in result.lower()


def test_search_schema_join_info():
    from agent import _run_tool
    result = _run_tool("search_schema", {"query": "join customers to sales"})
    assert "sales" in result.lower()


# ---------------------------------------------------------------------------
# search_business_rules tool
# ---------------------------------------------------------------------------

def test_search_rules_active_customer():
    from agent import _run_tool
    result = _run_tool("search_business_rules", {"query": "active customer"})
    assert "30 days" in result.lower()


def test_search_rules_closed_issue():
    from agent import _run_tool
    result = _run_tool("search_business_rules", {"query": "closed issue"})
    assert "resolution_date" in result.lower()


def test_unknown_tool():
    from agent import _run_tool
    result = _run_tool("nonexistent_tool", {})
    assert "Unknown tool" in result
