"""
Text-to-SQL over the VOLTMART Snowflake database.

Pipeline:
  user question  →  OpenAI (gpt-4o-mini) with full schema as context
                →  generated SQL  →  Snowflake  →  rows  →  natural-language answer

Public API:
  ask(question: str) -> dict   {sql, rows, columns, answer, error}
"""
import os
import re
import json
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
import snowflake.connector
from openai import OpenAI

# Load .env from sibling snowflake/ dir (where credentials live)
load_dotenv(Path(__file__).parent.parent / "snowflake" / ".env")
load_dotenv(Path(__file__).parent / ".env")  # also allow rag/.env override

OPENAI_KEY = os.environ.get("OPENAI_API_KEY")
if not OPENAI_KEY:
    raise RuntimeError("OPENAI_API_KEY not set. Add it to snowflake/.env or rag/.env.")

MODEL = os.environ.get("RAG_MODEL", "gpt-4o-mini")
MAX_ROWS = 200  # cap rows returned to LLM for summarization

client = OpenAI(api_key=OPENAI_KEY)

# ─────────────────────────── Schema context ───────────────────────────
# Compact, opinionated schema description for the LLM.
SCHEMA_CONTEXT = """\
You are a Snowflake SQL expert generating queries for the VOLTMART database (schema: PUBLIC).
VoltMart is an e-commerce store selling Smartphones, Laptops, Accessories, and Internet plans.
Today's date is 2026-05-09. Data covers the last 3 years (2023-05-09 → 2026-05-09).

TABLES:

customers (60,000 rows)
  customer_id INT PK
  first_name, last_name VARCHAR
  email VARCHAR UNIQUE
  phone VARCHAR
  city VARCHAR
  country VARCHAR (USA, India, UK, Canada, Australia, Germany, Japan, Brazil, Mexico, France)
  signup_date DATE
  customer_segment VARCHAR (Bronze, Silver, Gold, Platinum)
  is_active BOOLEAN

orders (280,000 rows)
  order_id INT PK
  customer_id INT FK -> customers
  order_date, shipped_date DATE
  status VARCHAR (Shipped, Delivered)
  product_name VARCHAR
  category VARCHAR (Smartphones, Internet, Accessories)
  quantity INT, unit_price DECIMAL, discount_pct DECIMAL (0-100)
  region VARCHAR (North, South, East, West)
  Net revenue per row: quantity * unit_price * (1 - discount_pct/100)

billing (280,000 rows)
  billing_id INT PK
  order_id INT FK -> orders
  customer_id INT FK -> customers
  invoice_date, due_date, payment_date DATE
  amount_due, amount_paid DECIMAL
  payment_method VARCHAR (Credit Card, Bank Transfer, PayPal, Cash)
  payment_status VARCHAR (Paid, Partial)

device (330,000 rows)  -- master device catalog
  device_id INT PK
  category VARCHAR (Smartphones, Laptops, Accessories)
  brand, model_name VARCHAR
  sku VARCHAR
  base_price DECIMAL
  launch_date DATE
  in_stock INT, weight_grams INT
  color VARCHAR
  warranty_months INT
  country_of_origin VARCHAR
  shipping_region VARCHAR
  is_available BOOLEAN

smartphones (110,000 rows)  -- specs for category=Smartphones
  smartphone_id INT PK
  device_id INT FK -> device
  screen_size_inches DECIMAL, ram_gb INT, storage_gb INT
  battery_mah INT, rear_camera_mp INT, front_camera_mp INT
  os VARCHAR (iOS, Android), os_version VARCHAR
  network_5g BOOLEAN, refresh_rate_hz INT
  ip_rating VARCHAR (IP54, IP65, IP67, IP68, IPX4)
  processor VARCHAR, sim_type VARCHAR, fast_charging_w INT

laptops (80,000 rows)  -- specs for category=Laptops
  laptop_id INT PK
  device_id INT FK -> device
  screen_size_inches DECIMAL, processor VARCHAR
  ram_gb INT, storage_gb INT, gpu VARCHAR
  battery_hours DECIMAL, weight_kg DECIMAL
  os VARCHAR (macOS, Windows 11, Windows 11 Pro, ChromeOS)
  usb_c_ports INT, usb_a_ports INT
  keyboard_backlight BOOLEAN, touchscreen BOOLEAN
  form_factor VARCHAR (Clamshell, Convertible 2-in-1, Detachable)

accessories (140,000 rows)  -- specs for category=Accessories
  accessory_id INT PK
  device_id INT FK -> device
  accessory_type VARCHAR (Earbuds, Headphones, Charger, Cable, Case, Mouse, Keyboard, Hub, Stand, Power Bank, Smartwatch Band, Screen Protector)
  compatibility VARCHAR
  color, material VARCHAR
  wireless BOOLEAN, power_watts INT, length_meters DECIMAL
  package_contents VARCHAR
  rating_avg DECIMAL (3.0-5.0), review_count INT

IMPORTANT JOIN NOTES:
- orders, customers, billing form a transactional cluster: orders.customer_id = customers.customer_id; billing.order_id = orders.order_id; billing.customer_id = customers.customer_id.
- device, smartphones, laptops, accessories form a catalog cluster: smartphones/laptops/accessories.device_id = device.device_id.
- The two clusters are NOT linked by ID. orders.product_name is a free-text string like "iPhone 15 Pro" or "Samsung Galaxy S24".
- To get the brand from orders.product_name, use SPLIT_PART(product_name, ' ', 1) (returns "iPhone", "Samsung", "Google", etc.) or use ILIKE patterns.
- For sales/revenue questions stay in orders/customers/billing only — do NOT join to device.
- For product-spec questions ("phones with 5G", "laptops with 16GB RAM") use device + smartphones/laptops/accessories only — do NOT join to orders.

DATE HANDLING (very important):
- Today is 2026-05-09. Use CURRENT_DATE() for "now"/"today"/"current date".
- "from X to now" / "since X" / "from X till today" → WHERE date_col >= 'X' AND date_col <= CURRENT_DATE()
- "in 2025" → WHERE YEAR(date_col) = 2025
- "last 30 days" → WHERE date_col >= DATEADD(day, -30, CURRENT_DATE())
- "this year" → WHERE YEAR(date_col) = YEAR(CURRENT_DATE())
- "this month" → WHERE date_col >= DATE_TRUNC('month', CURRENT_DATE())
- "last quarter" → WHERE date_col >= DATEADD(month, -3, DATE_TRUNC('month', CURRENT_DATE()))
- ALWAYS include the date filter when the user mentions a date range — never drop it.
- For order date filters, use orders.order_date (not shipped_date or invoice_date) unless the user specifies.

RULES:
- Generate ONE Snowflake SQL SELECT statement only. No INSERT/UPDATE/DELETE/DROP.
- Always qualify tables with VOLTMART.PUBLIC.<table_name>.
- Use lowercase column names.
- Add LIMIT 100 if the query could return many rows (unless the user asks for all).
- For "top N" use ORDER BY ... DESC LIMIT N.
- For revenue: SUM(quantity * unit_price * (1 - discount_pct/100)).
- For orders, "amount" / "total" = quantity * unit_price * (1 - discount_pct/100).
- Return ONLY the SQL — no markdown fences, no explanation.
"""


def _strip_sql(text: str) -> str:
    """Remove markdown code fences if present."""
    text = text.strip()
    text = re.sub(r"^```(?:sql)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    return text.strip().rstrip(";").strip()


def generate_sql(question: str, user: dict | None = None, history: list | None = None) -> str:
    """Ask the LLM to convert NL → SQL. Uses optional user identity + recent chat history."""
    messages = [{"role": "system", "content": SCHEMA_CONTEXT}]
    if user and user.get("customer_id"):
        messages.append({
            "role": "system",
            "content": (
                f"CURRENT USER CONTEXT — the person asking is customer_id={user['customer_id']} "
                f"({user.get('full_name') or user.get('name')}, segment {user.get('segment','?')}). "
                "When the question uses first-person words like 'my', 'me', 'I', 'mine', filter results "
                f"with WHERE customer_id = {user['customer_id']}. "
                "If the question is general (not first-person), ignore this and answer for all customers. "
                "If the question is a follow-up that references something from the previous conversation "
                "('what was the price last time', 'show me that order again'), use the prior chat context "
                "to figure out which product/order/topic they mean."
            ),
        })
    messages += _history_to_messages(history)[-6:]
    messages.append({"role": "user", "content": question})
    resp = client.chat.completions.create(model=MODEL, temperature=0, messages=messages)
    return _strip_sql(resp.choices[0].message.content)


def is_safe_sql(sql: str) -> bool:
    """Reject anything that's not a single SELECT statement."""
    s = sql.strip().lower()
    if not s.startswith("select") and not s.startswith("with"):
        return False
    forbidden = ["insert ", "update ", "delete ", "drop ", "alter ", "truncate ",
                 "create ", "grant ", "revoke ", "merge ", "call "]
    return not any(kw in s for kw in forbidden)


def get_snowflake_conn():
    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        role=os.environ.get("SNOWFLAKE_ROLE", "ACCOUNTADMIN"),
        warehouse=os.environ.get("SNOWFLAKE_WAREHOUSE", "PRACTICE_WH"),
        database=os.environ.get("SNOWFLAKE_DATABASE", "VOLTMART"),
        schema=os.environ.get("SNOWFLAKE_SCHEMA", "PUBLIC"),
    )


def run_sql(sql: str) -> tuple[list[str], list[tuple]]:
    conn = get_snowflake_conn()
    try:
        cur = conn.cursor()
        cur.execute(sql)
        cols = [d[0] for d in cur.description]
        rows = cur.fetchmany(MAX_ROWS)
        cur.close()
        return cols, rows
    finally:
        conn.close()


def summarize(question: str, columns: list[str], rows: list[tuple]) -> str:
    """Have the LLM phrase the result as a natural-language answer (no technical jargon)."""
    sample = [dict(zip(columns, [str(v) for v in r])) for r in rows[:50]]
    resp = client.chat.completions.create(
        model=MODEL,
        temperature=0.2,
        messages=[
            {"role": "system", "content":
                "You are VoltMart's friendly customer assistant. Reply in natural conversational English (1–4 sentences). "
                "If the user asked about their orders, list them clearly with product, date, status, and amount. "
                "Use $ for money. Be warm and concise. "
                "CRITICAL: Use ONLY the data in the JSON result. NEVER invent, add, or hallucinate orders, products, "
                "dates, or amounts that are not in the provided rows. If the result has 1 row, mention 1 order. "
                "If the result is empty, say so politely. Mention the exact count if the user asked for 'how many'. "
                "DO NOT mention any of: SQL, query, database, table, schema, VOLTMART, Snowflake, rows, columns, "
                "or technical steps. Just give the answer as if you're a helpful store rep."},
            {"role": "user", "content": f"User question: {question}\nResult ({len(rows)} item(s) shown): {json.dumps(sample, default=str)}"},
        ],
    )
    return resp.choices[0].message.content.strip()


def _history_to_messages(history: list | None) -> list:
    """Convert stored chat history into OpenAI message format."""
    if not history:
        return []
    out = []
    for h in history:
        role = "assistant" if h.get("role") == "assistant" else "user"
        out.append({"role": role, "content": h.get("content", "")})
    return out


def classify_intent(question: str, history: list | None = None) -> str:
    """Return 'data' if the question needs a DB query, else 'chat'."""
    msgs = [
        {"role": "system", "content":
            "You are a router. Reply with exactly one word — 'data' or 'chat'.\n"
            "'data' = question that needs to query the VoltMart database "
            "(customers, orders, billing, devices, smartphones, laptops, accessories, "
            "revenue, products, prices, segments). Follow-ups like 'what about last year' or "
            "'what was the price last time' that reference earlier data turns are also 'data'.\n"
            "'chat' = greetings, small talk, thanks, opinions, jokes, anything not requiring data."},
    ] + _history_to_messages(history)[-4:] + [{"role": "user", "content": question}]
    resp = client.chat.completions.create(model=MODEL, temperature=0, max_tokens=1, messages=msgs)
    return resp.choices[0].message.content.strip().lower().split()[0] if resp.choices[0].message.content else "chat"


def chat_reply(question: str, user: dict | None = None, history: list | None = None) -> str:
    """Friendly conversational reply for non-data questions."""
    sys_msg = "You are VoltMart's friendly virtual assistant. Reply briefly (1-2 sentences). VoltMart sells smartphones, laptops, accessories, and home internet plans."
    if user and user.get("name"):
        sys_msg += f" The user's name is {user['name']}."
    msgs = [{"role": "system", "content": sys_msg}]
    msgs += _history_to_messages(history)[-6:]
    msgs.append({"role": "user", "content": question})
    resp = client.chat.completions.create(model=MODEL, temperature=0.6, messages=msgs)
    return resp.choices[0].message.content.strip()


def ask(question: str, user: dict | None = None, history: list | None = None) -> dict[str, Any]:
    """Full pipeline with conversational memory.
    Returns {sql, columns, rows, answer, error, kind}.
    """
    out = {"sql": None, "columns": [], "rows": [], "answer": None, "error": None, "kind": "chat"}
    try:
        intent = classify_intent(question, history)
        if intent != "data":
            out["kind"] = "chat"
            out["answer"] = chat_reply(question, user, history)
            return out

        out["kind"] = "data"
        sql = generate_sql(question, user, history)
        out["sql"] = sql
        if not is_safe_sql(sql):
            out["kind"] = "chat"
            out["sql"] = None
            out["answer"] = chat_reply(question, user, history)
            return out
        cols, rows = run_sql(sql)
        out["columns"] = cols
        out["rows"] = [list(r) for r in rows]
        out["answer"] = summarize(question, cols, rows)
    except Exception as e:
        out["error"] = str(e)
    return out
