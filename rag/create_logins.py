"""
Generate 20 admin/demo logins from existing VoltMart customers.

The credentials are saved to rag/admin_logins.json (gitignored) and used by the
/login endpoint in server.py. They are NOT shipped in the static UI source —
the only way to learn them is via direct access to this file or the terminal output.
"""
import json
import os
import random
import string
from pathlib import Path

from dotenv import load_dotenv
import snowflake.connector

load_dotenv(Path(__file__).parent.parent / "snowflake" / ".env")

NUM_LOGINS = 20
OUT = Path(__file__).parent / "admin_logins.json"


def random_password(length=10):
    chars = string.ascii_letters + string.digits + "@#"
    return "".join(random.choices(chars, k=length))


def main():
    random.seed()  # use system entropy for passwords
    conn = snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        warehouse="PRACTICE_WH",
        database="VOLTMART",
        schema="PUBLIC",
    )
    cur = conn.cursor()

    # Pick 20 random active Gold/Platinum customers
    cur.execute("""
        SELECT customer_id, first_name, last_name, email, customer_segment, country
        FROM customers
        WHERE is_active = TRUE
          AND customer_segment IN ('Gold', 'Platinum')
        ORDER BY RANDOM()
        LIMIT %s
    """, (NUM_LOGINS,))
    rows = cur.fetchall()
    cur.close()
    conn.close()

    logins = []
    seen_usernames = set()
    for cid, first, last, email, segment, country in rows:
        # username: first name lowercase, dedupe with customer_id suffix if needed
        base = first.lower()
        username = base if base not in seen_usernames else f"{base}{cid}"
        seen_usernames.add(username)
        password = random_password()
        logins.append({
            "username": username,
            "password": password,
            "customer_id": cid,
            "name": f"{first} {last}",
            "email": email,
            "segment": segment,
            "country": country,
        })

    OUT.write_text(json.dumps(logins, indent=2))

    # Also write a human-readable .txt file
    OUT_TXT = OUT.with_suffix(".txt")
    lines = [
        f"VoltMart Demo Logins ({len(logins)} customers from VOLTMART.customers, segment Gold/Platinum)",
        "=" * 90,
        f"{'USERNAME':<14} {'PASSWORD':<14} {'FULL NAME':<28} {'SEGMENT':<10} {'COUNTRY':<12} CUSTOMER_ID",
        "-" * 90,
    ]
    for u in logins:
        lines.append(f"{u['username']:<14} {u['password']:<14} {u['name']:<28} {u['segment']:<10} {u['country']:<12} {u['customer_id']}")
    lines += [
        "",
        "Use any of these on http://localhost:8000/login.html (RAG server must be running on port 5050).",
        "Or use the default demo: dude / dude",
    ]
    OUT_TXT.write_text("\n".join(lines))

    print(f"\n✅ Wrote {len(logins)} logins to {OUT.name} and {OUT_TXT.name}\n")
    print("\n".join(lines[2:-3]))


if __name__ == "__main__":
    main()
