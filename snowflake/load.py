"""
Load the 50MB practice dataset (customers, orders, billing) into Snowflake.

Workflow:
  1. Read credentials from .env
  2. Connect to Snowflake
  3. Run setup.sql (creates warehouse, db, schema, tables, stage)
  4. PUT each CSV onto the internal stage
  5. COPY INTO each table
  6. Print row counts to verify

Usage:
  cp .env.example .env       # then fill in credentials
  pip install -r requirements.txt
  python load.py             # full run: setup + load
  python load.py --no-setup  # skip DDL (tables already exist)
  python load.py --verify    # only print row counts
"""
import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
import snowflake.connector

HERE = Path(__file__).parent
DATASET_DIR = HERE.parent / "dataset"
SETUP_SQL = HERE / "setup.sql"

CSV_FILES = [
    ("customers.csv", "customers"),
    ("orders.csv", "orders"),
    ("billing.csv", "billing"),
    ("device.csv", "device"),
    ("smartphones.csv", "smartphones"),
    ("laptops.csv", "laptops"),
    ("accessories.csv", "accessories"),
]


def get_connection():
    load_dotenv(HERE / ".env")
    required = ["SNOWFLAKE_ACCOUNT", "SNOWFLAKE_USER", "SNOWFLAKE_PASSWORD"]
    missing = [k for k in required if not os.environ.get(k)]
    if missing:
        sys.exit(f"❌ Missing env vars: {', '.join(missing)}. Did you copy .env.example to .env?")
    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        role=os.environ.get("SNOWFLAKE_ROLE", "ACCOUNTADMIN"),
        warehouse=os.environ.get("SNOWFLAKE_WAREHOUSE", "PRACTICE_WH"),
        database=os.environ.get("SNOWFLAKE_DATABASE", "PRACTICE_DB"),
        schema=os.environ.get("SNOWFLAKE_SCHEMA", "PUBLIC"),
    )


def run_sql_file(cur, path: Path):
    print(f"▶ Running {path.name}...")
    sql_text = path.read_text()
    # split on semicolons (simple; works for our DDL)
    for stmt in [s.strip() for s in sql_text.split(";") if s.strip()]:
        cur.execute(stmt)
    print("  ✓ setup complete")


def upload_and_copy(cur, csv_path: Path, table: str):
    print(f"\n▶ Loading {csv_path.name} → {table}")

    # PUT the file onto the internal stage (auto-compresses to .gz)
    abs_path = str(csv_path.absolute()).replace("\\", "/")
    put_sql = f"PUT 'file://{abs_path}' @practice_stage AUTO_COMPRESS=TRUE OVERWRITE=TRUE"
    cur.execute(put_sql)
    for row in cur:
        print(f"  PUT: {row[0]} {row[6]} ({row[2]} bytes → {row[3]} bytes gzipped)")

    # COPY INTO with the file format we created
    copy_sql = f"""
        COPY INTO {table}
        FROM @practice_stage/{csv_path.name}.gz
        FILE_FORMAT = (FORMAT_NAME = csv_format)
        ON_ERROR = 'ABORT_STATEMENT'
    """
    cur.execute(copy_sql)
    for row in cur:
        # row[0]=file, row[1]=status, row[2]=rows_parsed, row[3]=rows_loaded, ...
        print(f"  COPY: {row[1]} — {row[3]} rows loaded ({row[2]} parsed)")


def verify_counts(cur):
    print("\n▶ Verifying row counts...")
    for _, table in CSV_FILES:
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        n = cur.fetchone()[0]
        print(f"  {table:<12} {n:>10,} rows")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--no-setup", action="store_true", help="Skip running setup.sql")
    p.add_argument("--verify", action="store_true", help="Only verify row counts")
    args = p.parse_args()

    conn = get_connection()
    cur = conn.cursor()
    try:
        print(f"✓ Connected to {os.environ['SNOWFLAKE_ACCOUNT']} as {os.environ['SNOWFLAKE_USER']}")

        if args.verify:
            verify_counts(cur)
            return

        if not args.no_setup:
            run_sql_file(cur, SETUP_SQL)

        for fname, table in CSV_FILES:
            csv_path = DATASET_DIR / fname
            if not csv_path.exists():
                sys.exit(f"❌ {csv_path} not found. Run dataset/generate.py first.")
            upload_and_copy(cur, csv_path, table)

        verify_counts(cur)
        print("\n✅ All done.")

    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()
