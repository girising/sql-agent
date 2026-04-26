# SQL Agent — Claude LLM + Dual Vector Store RAG

A Python agent that answers natural-language questions about a sales database by:
1. Retrieving relevant **schema info** and **business rules** from two ChromaDB vector stores
2. Having Claude write the correct SQL
3. Executing the SQL against a local SQLite database and returning formatted results

---

## Architecture

```
User Question
      │
      ▼
 Claude Agent  ──── search_schema ────▶  Vector Store 1: schema_info
      │                                  (tables, columns, joins)
      ├──── search_business_rules ──▶  Vector Store 2: business_rules
      │                                  (active customer, closed issue, …)
      └──── execute_sql ────────────▶  SQLite Database
                                         └─ returns results to user
```

### Vector Stores (ChromaDB)

| Store | Documents | Purpose |
|---|---|---|
| `schema_info` | 13 docs | Table definitions, column names, FK join paths |
| `business_rules` | 8 docs | Domain definitions with SQL patterns |

### Database Tables (SQLite)

| Table | Description |
|---|---|
| `customers` | Customer accounts |
| `customer_hierarchy` | Loyalty tiers: platinum › gold › silver › bronze |
| `products` | Product catalogue |
| `product_categories` | Two-level category tree (e.g. Electronics → Laptops) |
| `sales` | Sales transactions |
| `issues` | Customer support tickets |

---

## Business Rules

| Term | Definition |
|---|---|
| **Active customer** | Has at least one order in the last 30 days |
| **Inactive customer** | No orders in the last 30 days |
| **Closed issue** | `resolution_date IS NOT NULL` |
| **Open issue** | `resolution_date IS NULL` |
| **Revenue** | `SUM(sales.amount)` — amount already includes quantity |

---

## Quickstart

### 1. Clone and install

```bash
git clone <repo-url>
cd sql-agent
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Set your API key

```bash
cp .env.example .env
# edit .env and set ANTHROPIC_API_KEY=sk-ant-...
```

### 3. Run setup (one time)

```bash
python setup.py
```

This creates:
- `data/sales.db` — SQLite database with dummy data
- `data/chroma/` — ChromaDB vector store files

### 4. Start the agent

```bash
python main.py
```

---

## Example Questions

```
How many active customers do we have?
List all inactive customers with the date of their last order.
Show all open issues with customer names.
Which platinum-tier customers are currently inactive?
What are the top 3 products by total revenue?
How much has each customer spent? Sort by highest spend.
Show all sales from the Electronics category.
Which active customers bought a laptop?
```

---

## Project Structure

```
sql-agent/
├── .env.example       # API key template
├── .gitignore
├── requirements.txt
├── database.py        # SQLite schema + dummy data loader
├── vector_store.py    # ChromaDB setup and search functions
├── agent.py           # Claude tool-use agentic loop
├── setup.py           # One-time database + vector store init
└── main.py            # Interactive CLI
```

---

## Dependencies

| Package | Purpose |
|---|---|
| `anthropic` | Claude API + tool use |
| `chromadb` | Local vector store (auto-downloads embedding model) |
| `python-dotenv` | `.env` file loading |
| `tabulate` | Formatted table output |

> **Note:** ChromaDB downloads a small embedding model (`all-MiniLM-L6-v2`) on first run. This is normal and takes ~30 seconds once.

---

## How the Agent Works

The agent runs a loop using Claude's tool-use feature:

1. Claude receives the user question
2. It calls `search_schema` and/or `search_business_rules` to retrieve context
3. It writes SQL based on the retrieved context
4. It calls `execute_sql` to run the query
5. It formats and returns the result

Claude may call tools multiple times before giving a final answer (e.g., look up schema, look up a business rule, then run SQL).
