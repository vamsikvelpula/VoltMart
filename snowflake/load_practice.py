"""
Load the same dataset into PRACTICE_DB (in addition to VOLTMART).
Reuses connection + load helpers from load.py.
"""
import os

# Override database before importing load module
os.environ["SNOWFLAKE_DATABASE"] = "PRACTICE_DB"

from dotenv import load_dotenv
load_dotenv()
os.environ["SNOWFLAKE_DATABASE"] = "PRACTICE_DB"

from load import get_connection, upload_and_copy, verify_counts, CSV_FILES, DATASET_DIR

SETUP_SQL = """
CREATE WAREHOUSE IF NOT EXISTS PRACTICE_WH WAREHOUSE_SIZE='XSMALL' AUTO_SUSPEND=60 AUTO_RESUME=TRUE INITIALLY_SUSPENDED=TRUE;
CREATE DATABASE IF NOT EXISTS PRACTICE_DB;
USE DATABASE PRACTICE_DB;
USE SCHEMA PUBLIC;
USE WAREHOUSE PRACTICE_WH;

CREATE OR REPLACE TABLE customers (
  customer_id INT PRIMARY KEY,
  first_name VARCHAR(50),
  last_name VARCHAR(50),
  email VARCHAR(100) UNIQUE,
  phone VARCHAR(20),
  city VARCHAR(50),
  country VARCHAR(50),
  signup_date DATE,
  customer_segment VARCHAR(20),
  is_active BOOLEAN
);

CREATE OR REPLACE TABLE orders (
  order_id INT PRIMARY KEY,
  customer_id INT REFERENCES customers(customer_id),
  order_date DATE,
  shipped_date DATE,
  status VARCHAR(20),
  product_name VARCHAR(100),
  category VARCHAR(50),
  quantity INT,
  unit_price DECIMAL(10,2),
  discount_pct DECIMAL(5,2),
  region VARCHAR(30)
);

CREATE OR REPLACE TABLE billing (
  billing_id INT PRIMARY KEY,
  order_id INT REFERENCES orders(order_id),
  customer_id INT REFERENCES customers(customer_id),
  invoice_date DATE,
  due_date DATE,
  amount_due DECIMAL(10,2),
  amount_paid DECIMAL(10,2),
  payment_date DATE,
  payment_method VARCHAR(30),
  payment_status VARCHAR(20)
);

CREATE OR REPLACE FILE FORMAT csv_format
  TYPE = CSV FIELD_DELIMITER = ',' SKIP_HEADER = 1
  FIELD_OPTIONALLY_ENCLOSED_BY = '"' NULL_IF = ('', 'NULL') EMPTY_FIELD_AS_NULL = TRUE;

CREATE OR REPLACE STAGE practice_stage FILE_FORMAT = csv_format;
"""


def main():
    conn = get_connection()
    cur = conn.cursor()
    try:
        print("✓ Setting up PRACTICE_DB...")
        for stmt in [s.strip() for s in SETUP_SQL.split(";") if s.strip()]:
            cur.execute(stmt)
        print("  ✓ tables created")

        for fname, table in CSV_FILES:
            upload_and_copy(cur, DATASET_DIR / fname, table)

        verify_counts(cur)
        print("\n✅ PRACTICE_DB loaded.")
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()
