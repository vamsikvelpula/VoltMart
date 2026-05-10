"""
CLI for the VoltMart text-to-SQL RAG.

Usage:
  python ask.py "how many gold customers are in the USA?"
  python ask.py "top 5 smartphone brands by revenue last year"
  python ask.py "average laptop price by brand for Apple and Dell"
"""
import sys
import json
from text_to_sql import ask


def main():
    if len(sys.argv) < 2:
        print("Usage: python ask.py \"<your question>\"")
        sys.exit(1)
    question = " ".join(sys.argv[1:])

    print(f"\n❓ {question}\n")
    result = ask(question)

    if result["error"]:
        print(f"❌ Error: {result['error']}")
        if result["sql"]:
            print(f"\nSQL was:\n{result['sql']}")
        sys.exit(2)

    print(f"📝 SQL:\n{result['sql']}\n")

    cols = result["columns"]
    rows = result["rows"]
    if rows:
        # quick tabular print (first 10 rows)
        print(f"📊 Result ({len(rows)} rows):")
        widths = [max(len(str(c)), max((len(str(r[i])) for r in rows[:10]), default=0)) for i, c in enumerate(cols)]
        sep = "  ".join("-" * w for w in widths)
        print("  ".join(c.ljust(w) for c, w in zip(cols, widths)))
        print(sep)
        for r in rows[:10]:
            print("  ".join(str(v).ljust(w) for v, w in zip(r, widths)))
        if len(rows) > 10:
            print(f"  ... ({len(rows) - 10} more rows)")
        print()

    print(f"💬 {result['answer']}\n")


if __name__ == "__main__":
    main()
