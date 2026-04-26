"""Interactive CLI for the SQL agent."""
import os
import sys

from dotenv import load_dotenv

load_dotenv()

if not os.getenv("ANTHROPIC_API_KEY"):
    print("Error: ANTHROPIC_API_KEY is not set.")
    print("Copy .env.example to .env and add your key, then re-run.")
    sys.exit(1)

if not os.path.exists(os.path.join("data", "sales.db")):
    print("Database not found. Run setup first:  python setup.py")
    sys.exit(1)

from agent import ask

SAMPLE_QUESTIONS = [
    "How many active customers do we have?",
    "List all inactive customers with the date of their last order.",
    "Show all open issues with the customer name.",
    "Which customers have closed issues? List their names and issue count.",
    "What are the top 3 products by total revenue?",
    "Which platinum-tier customers are currently inactive?",
    "How much has each customer spent in total? Sort by highest spend.",
    "Show me all sales from the Electronics category.",
    "How many open vs closed issues are there per customer?",
    "Which active customers bought a laptop?",
]


def print_examples() -> None:
    print("\nSample questions:")
    for i, q in enumerate(SAMPLE_QUESTIONS, 1):
        print(f"  {i:2}. {q}")
    print()


def main() -> None:
    print("=" * 60)
    print("  SQL Agent — powered by Claude")
    print("  Type a question, 'examples' to see samples, or 'quit'.")
    print("=" * 60)
    print()

    while True:
        try:
            question = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye!")
            break

        if not question:
            continue

        if question.lower() in ("quit", "exit", "q"):
            print("Goodbye!")
            break

        if question.lower() in ("examples", "help", "?"):
            print_examples()
            continue

        print()
        answer = ask(question, verbose=True)
        print(f"\nAgent:\n{answer}")
        print("\n" + "-" * 60 + "\n")


if __name__ == "__main__":
    main()
