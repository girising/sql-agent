"""ChromaDB vector stores for schema info and business rules."""
import os

import chromadb

CHROMA_PATH = os.path.join("data", "chroma")

# ---------------------------------------------------------------------------
# Schema documents — one per table + one per important join relationship
# ---------------------------------------------------------------------------
SCHEMA_DOCS = [
    {
        "id": "table_customers",
        "text": (
            "Table: customers. "
            "Columns: customer_id (INTEGER PRIMARY KEY), name (TEXT), email (TEXT UNIQUE), "
            "hierarchy_id (INTEGER, FK → customer_hierarchy.hierarchy_id), "
            "created_at (TEXT date YYYY-MM-DD). "
            "Stores core customer account information."
        ),
    },
    {
        "id": "table_customer_hierarchy",
        "text": (
            "Table: customer_hierarchy. "
            "Columns: hierarchy_id (INTEGER PRIMARY KEY), level (TEXT — 'platinum', 'gold', 'silver', 'bronze'), "
            "parent_id (INTEGER, self-referential FK → customer_hierarchy.hierarchy_id), "
            "description (TEXT). "
            "Represents the customer loyalty-tier classification tree."
        ),
    },
    {
        "id": "table_products",
        "text": (
            "Table: products. "
            "Columns: product_id (INTEGER PRIMARY KEY), name (TEXT), "
            "category_id (INTEGER, FK → product_categories.category_id), "
            "price (REAL), sku (TEXT UNIQUE). "
            "Contains the full product catalogue."
        ),
    },
    {
        "id": "table_product_categories",
        "text": (
            "Table: product_categories. "
            "Columns: category_id (INTEGER PRIMARY KEY), name (TEXT), "
            "parent_category_id (INTEGER, self-referential FK → product_categories.category_id). "
            "Two-level category tree: top-level categories have parent_category_id = NULL; "
            "sub-categories have a non-null parent_category_id."
        ),
    },
    {
        "id": "table_sales",
        "text": (
            "Table: sales. "
            "Columns: sale_id (INTEGER PRIMARY KEY), customer_id (INTEGER, FK → customers.customer_id), "
            "product_id (INTEGER, FK → products.product_id), quantity (INTEGER), "
            "sale_date (TEXT date YYYY-MM-DD), amount (REAL — total line value). "
            "Each row is one sales transaction line."
        ),
    },
    {
        "id": "table_issues",
        "text": (
            "Table: issues. "
            "Columns: issue_id (INTEGER PRIMARY KEY), customer_id (INTEGER, FK → customers.customer_id), "
            "title (TEXT), description (TEXT), created_date (TEXT date YYYY-MM-DD), "
            "resolution_date (TEXT date YYYY-MM-DD, NULL when unresolved). "
            "Tracks customer support tickets."
        ),
    },
    {
        "id": "join_customers_hierarchy",
        "text": (
            "Join — customers to customer_hierarchy: "
            "customers.hierarchy_id = customer_hierarchy.hierarchy_id. "
            "Use to get the tier level (platinum/gold/silver/bronze) for each customer."
        ),
    },
    {
        "id": "join_customers_sales",
        "text": (
            "Join — customers to sales: "
            "customers.customer_id = sales.customer_id. "
            "Use to retrieve all orders/purchases made by a customer."
        ),
    },
    {
        "id": "join_sales_products",
        "text": (
            "Join — sales to products: "
            "sales.product_id = products.product_id. "
            "Use to find which products were sold in each transaction."
        ),
    },
    {
        "id": "join_products_categories",
        "text": (
            "Join — products to product_categories: "
            "products.category_id = product_categories.category_id. "
            "Use to filter or group products by their category."
        ),
    },
    {
        "id": "join_customers_issues",
        "text": (
            "Join — customers to issues: "
            "customers.customer_id = issues.customer_id. "
            "Use to find support tickets raised by a specific customer."
        ),
    },
    {
        "id": "self_join_categories",
        "text": (
            "Self-join — product_categories parent/child hierarchy: "
            "JOIN product_categories child ON child.parent_category_id = parent.category_id. "
            "Use to find all sub-categories under a top-level category, e.g. all sub-categories of Electronics."
        ),
    },
    {
        "id": "self_join_customer_hierarchy",
        "text": (
            "Self-join — customer_hierarchy parent/child tiers: "
            "JOIN customer_hierarchy child ON child.parent_id = parent.hierarchy_id. "
            "Use to traverse the customer tier hierarchy, e.g. all tiers below gold."
        ),
    },
]

# ---------------------------------------------------------------------------
# Business-rules documents
# ---------------------------------------------------------------------------
BUSINESS_RULES_DOCS = [
    {
        "id": "rule_active_customer",
        "text": (
            "Business Rule — Active Customer: "
            "A customer is ACTIVE if they have placed at least one order within the last 30 days. "
            "SQL pattern: "
            "EXISTS (SELECT 1 FROM sales s "
            "WHERE s.customer_id = c.customer_id "
            "AND s.sale_date >= DATE('now', '-30 days'))"
        ),
    },
    {
        "id": "rule_inactive_customer",
        "text": (
            "Business Rule — Inactive Customer: "
            "A customer is INACTIVE if they have NO orders in the last 30 days "
            "(either zero orders ever, or most recent order is older than 30 days). "
            "SQL pattern: "
            "NOT EXISTS (SELECT 1 FROM sales s "
            "WHERE s.customer_id = c.customer_id "
            "AND s.sale_date >= DATE('now', '-30 days'))"
        ),
    },
    {
        "id": "rule_closed_issue",
        "text": (
            "Business Rule — Closed Issue: "
            "An issue/ticket is CLOSED when resolution_date IS NOT NULL. "
            "A non-null resolution_date means the issue has been resolved. "
            "SQL pattern: issues.resolution_date IS NOT NULL"
        ),
    },
    {
        "id": "rule_open_issue",
        "text": (
            "Business Rule — Open Issue: "
            "An issue/ticket is OPEN when resolution_date IS NULL. "
            "A null resolution_date means the issue has not yet been resolved. "
            "SQL pattern: issues.resolution_date IS NULL"
        ),
    },
    {
        "id": "rule_customer_tiers",
        "text": (
            "Business Rule — Customer Tiers (highest to lowest): platinum > gold > silver > bronze. "
            "Platinum is the top loyalty tier. "
            "The tier name is stored in customer_hierarchy.level as lowercase text."
        ),
    },
    {
        "id": "rule_revenue",
        "text": (
            "Business Rule — Revenue: "
            "Total revenue is SUM(sales.amount). "
            "The amount column already represents the full line value (price × quantity at time of sale). "
            "Do not multiply by quantity again."
        ),
    },
    {
        "id": "rule_category_hierarchy",
        "text": (
            "Business Rule — Product Category Hierarchy: "
            "Top-level categories (parent_category_id IS NULL): Electronics, Clothing, Food & Beverages. "
            "Sub-categories under Electronics: Laptops, Smartphones. "
            "Sub-categories under Clothing: Men's Wear, Women's Wear. "
            "Sub-categories under Food & Beverages: Beverages, Snacks."
        ),
    },
    {
        "id": "rule_last_order_date",
        "text": (
            "Business Rule — Last Order Date: "
            "A customer's most recent purchase date is MAX(sales.sale_date) grouped by customer_id. "
            "Use this to show when an inactive customer last bought something."
        ),
    },
]


def _get_client() -> chromadb.PersistentClient:
    os.makedirs(CHROMA_PATH, exist_ok=True)
    return chromadb.PersistentClient(path=CHROMA_PATH)


def setup_vector_stores() -> None:
    client = _get_client()

    schema_col = client.get_or_create_collection("schema_info")
    if schema_col.count() == 0:
        schema_col.add(
            ids=[d["id"] for d in SCHEMA_DOCS],
            documents=[d["text"] for d in SCHEMA_DOCS],
        )
        print(f"  Loaded {len(SCHEMA_DOCS)} schema documents.")
    else:
        print(f"  Schema store already loaded ({schema_col.count()} docs).")

    rules_col = client.get_or_create_collection("business_rules")
    if rules_col.count() == 0:
        rules_col.add(
            ids=[d["id"] for d in BUSINESS_RULES_DOCS],
            documents=[d["text"] for d in BUSINESS_RULES_DOCS],
        )
        print(f"  Loaded {len(BUSINESS_RULES_DOCS)} business-rule documents.")
    else:
        print(f"  Rules store already loaded ({rules_col.count()} docs).")


def search_schema(query: str, n_results: int = 5) -> list[str]:
    client = _get_client()
    col = client.get_or_create_collection("schema_info")
    n = min(n_results, col.count())
    results = col.query(query_texts=[query], n_results=n)
    return results["documents"][0]


def search_business_rules(query: str, n_results: int = 3) -> list[str]:
    client = _get_client()
    col = client.get_or_create_collection("business_rules")
    n = min(n_results, col.count())
    results = col.query(query_texts=[query], n_results=n)
    return results["documents"][0]
