"""Claude SQL agent — tool-use agentic loop."""
import json
import sqlite3

import anthropic
from tabulate import tabulate

from database import DB_PATH, get_connection
from vector_store import search_schema, search_business_rules

MODEL = "claude-sonnet-4-6"

TOOLS = [
    {
        "name": "search_schema",
        "description": (
            "Search the schema vector store for relevant table definitions, column names, "
            "data types, and join relationships. Always call this before writing SQL to "
            "confirm exact table and column names."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Natural-language description of the schema info you need.",
                }
            },
            "required": ["query"],
        },
    },
    {
        "name": "search_business_rules",
        "description": (
            "Search the business-rules vector store for domain definitions and SQL patterns. "
            "Call this whenever the question uses terms like 'active customer', 'inactive customer', "
            "'open issue', 'closed issue', 'revenue', 'tier', or any business concept."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Natural-language description of the business rule you need.",
                }
            },
            "required": ["query"],
        },
    },
    {
        "name": "execute_sql",
        "description": (
            "Execute a SQL SELECT query against the SQLite database and return the results "
            "as a formatted table. Only SELECT statements are allowed."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "sql": {
                    "type": "string",
                    "description": "A valid SQLite SELECT statement.",
                }
            },
            "required": ["sql"],
        },
    },
]

SYSTEM_PROMPT = """\
You are a SQL analytics agent for a sales database. When a user asks a question:

1. Call search_schema to retrieve relevant table/column definitions and join info.
2. Call search_business_rules when the question involves domain terms such as:
   "active customer", "inactive customer", "open issue", "closed issue", "revenue", "tier".
3. Write precise SQLite SQL based on the retrieved context, then call execute_sql.
4. Present the results clearly. If the result set is empty, say so explicitly.

Rules:
- Always retrieve context from vector stores before writing SQL.
- You may call tools multiple times if needed (e.g., look up schema, look up rules, run SQL).
- Use DATE('now', '-30 days') for 30-day window calculations in SQLite.
- Never guess column or table names — look them up first.
"""


def _run_tool(name: str, tool_input: dict) -> str:
    if name == "search_schema":
        docs = search_schema(tool_input["query"])
        return "\n---\n".join(docs)

    if name == "search_business_rules":
        docs = search_business_rules(tool_input["query"])
        return "\n---\n".join(docs)

    if name == "execute_sql":
        sql = tool_input["sql"].strip()
        if not sql.upper().lstrip().startswith("SELECT"):
            return "Error: only SELECT statements are permitted."
        try:
            conn = get_connection()
            cursor = conn.execute(sql)
            rows = cursor.fetchall()
            headers = [d[0] for d in cursor.description]
            conn.close()
            if not rows:
                return "Query executed successfully — no rows returned."
            return tabulate(rows, headers=headers, tablefmt="github")
        except sqlite3.Error as e:
            return f"SQL error: {e}"

    return f"Unknown tool: {name}"


def ask(question: str, verbose: bool = True) -> str:
    """Run the agentic loop for a single user question and return the final answer."""
    client = anthropic.Anthropic()
    messages: list[dict] = [{"role": "user", "content": question}]

    while True:
        response = client.messages.create(
            model=MODEL,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )

        text_blocks = [b.text for b in response.content if b.type == "text"]
        tool_uses   = [b for b in response.content if b.type == "tool_use"]

        if response.stop_reason == "end_turn" or not tool_uses:
            return "\n".join(text_blocks) if text_blocks else "(no response)"

        # Append the assistant turn
        messages.append({"role": "assistant", "content": response.content})

        # Execute each tool call and collect results
        tool_results = []
        for tu in tool_uses:
            if verbose:
                preview = json.dumps(tu.input)[:100]
                print(f"  [tool] {tu.name}({preview})")
            result = _run_tool(tu.name, tu.input)
            tool_results.append(
                {"type": "tool_result", "tool_use_id": tu.id, "content": result}
            )

        messages.append({"role": "user", "content": tool_results})
