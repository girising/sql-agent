"""One-time setup: create the SQLite database and populate both ChromaDB vector stores."""
import os
import sys


def main() -> None:
    os.makedirs("data", exist_ok=True)

    print("Setting up SQLite database...")
    from database import get_connection, setup_schema, load_dummy_data
    conn = get_connection()
    setup_schema(conn)
    load_dummy_data(conn)
    conn.close()
    print("  Database ready → data/sales.db")

    print("\nSetting up ChromaDB vector stores...")
    from vector_store import setup_vector_stores
    setup_vector_stores()
    print("  Vector stores ready → data/chroma/")

    print("\nSetup complete. Run:  python main.py")


if __name__ == "__main__":
    main()
