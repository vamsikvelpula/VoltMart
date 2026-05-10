"""
Generate ~50MB random dataset across 3 related tables:
  customers.csv  (50,000 rows)
  orders.csv     (250,000 rows, FK -> customers)
  billing.csv    (250,000 rows, FK -> orders, customers)
"""
import csv
import os
import random
from datetime import date, timedelta

random.seed(42)

OUT_DIR = os.path.dirname(os.path.abspath(__file__))

NUM_CUSTOMERS = 60_000
NUM_ORDERS = 280_000
NUM_BILLING = 280_000  # one billing record per order (1:1)

FIRST_NAMES = [
    "James", "Mary", "John", "Patricia", "Robert", "Jennifer", "Michael", "Linda",
    "William", "Elizabeth", "David", "Barbara", "Richard", "Susan", "Joseph", "Jessica",
    "Thomas", "Sarah", "Charles", "Karen", "Christopher", "Nancy", "Daniel", "Lisa",
    "Matthew", "Margaret", "Anthony", "Betty", "Mark", "Sandra", "Donald", "Ashley",
    "Steven", "Kimberly", "Paul", "Emily", "Andrew", "Donna", "Joshua", "Michelle",
    "Kenneth", "Carol", "Kevin", "Amanda", "Brian", "Dorothy", "George", "Melissa",
    "Vamsi", "Krishna", "Priya", "Arjun", "Anika", "Rahul", "Neha", "Aarav",
    "Wei", "Min", "Yuki", "Hiro", "Chen", "Lin", "Hassan", "Fatima",
    "Carlos", "Maria", "Diego", "Sofia", "Liam", "Olivia", "Noah", "Emma",
]
LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson", "Thomas",
    "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson", "White",
    "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson", "Walker", "Young",
    "Allen", "King", "Wright", "Scott", "Torres", "Nguyen", "Hill", "Flores",
    "Green", "Adams", "Nelson", "Baker", "Hall", "Rivera", "Campbell", "Mitchell",
    "Velpula", "Patel", "Sharma", "Kumar", "Reddy", "Singh", "Khan", "Ali",
    "Wang", "Chen", "Liu", "Zhang", "Tanaka", "Suzuki", "Kim", "Park",
]
CITIES_BY_COUNTRY = {
    "USA": ["New York", "Los Angeles", "Chicago", "Houston", "Phoenix", "Philadelphia", "San Antonio", "San Diego", "Dallas", "Irving", "Austin", "Seattle", "Boston", "Denver", "Atlanta"],
    "India": ["Mumbai", "Delhi", "Bangalore", "Hyderabad", "Chennai", "Kolkata", "Pune", "Ahmedabad", "Jaipur", "Surat"],
    "UK": ["London", "Manchester", "Birmingham", "Leeds", "Glasgow", "Liverpool", "Bristol", "Edinburgh"],
    "Canada": ["Toronto", "Montreal", "Vancouver", "Calgary", "Ottawa", "Edmonton"],
    "Australia": ["Sydney", "Melbourne", "Brisbane", "Perth", "Adelaide"],
    "Germany": ["Berlin", "Munich", "Hamburg", "Frankfurt", "Cologne"],
    "Japan": ["Tokyo", "Osaka", "Kyoto", "Yokohama", "Nagoya"],
    "Brazil": ["Sao Paulo", "Rio de Janeiro", "Brasilia", "Salvador"],
    "Mexico": ["Mexico City", "Guadalajara", "Monterrey", "Puebla"],
    "France": ["Paris", "Marseille", "Lyon", "Toulouse", "Nice"],
}
COUNTRIES = list(CITIES_BY_COUNTRY.keys())

SEGMENTS = ["Bronze", "Silver", "Gold", "Platinum"]
SEGMENT_WEIGHTS = [50, 30, 15, 5]

# Date range: last 3 years (today is 2026-05-09)
DATE_START = date(2023, 5, 9)
DATE_END = date(2026, 5, 9)

PRODUCTS_BY_CATEGORY = {
    "Smartphones": [
        "iPhone 15 Pro", "iPhone 15", "iPhone 14 Pro Max", "iPhone 14", "iPhone SE",
        "Samsung Galaxy S24 Ultra", "Samsung Galaxy S24", "Samsung Galaxy S23", "Samsung Galaxy A54", "Samsung Galaxy Z Flip 5",
        "Samsung Galaxy Z Fold 5", "Google Pixel 8 Pro", "Google Pixel 8", "Google Pixel 7a", "Google Pixel Fold",
        "OnePlus 12", "OnePlus 11", "OnePlus Nord 3", "Motorola Edge 40", "Motorola Razr 40 Ultra",
        "Nothing Phone 2", "Xiaomi 14 Pro", "Xiaomi Redmi Note 13", "Sony Xperia 1 V", "Asus ROG Phone 7",
    ],
    "Internet": [
        "Home Internet 100 Mbps Plan", "Home Internet 300 Mbps Plan", "Home Internet 500 Mbps Plan",
        "Home Internet 1 Gbps Fiber Plan", "Home Internet 2 Gbps Fiber Plan",
        "5G Mobile Hotspot Plan", "5G Home Internet Gateway", "5G Pro Internet Plan",
        "Verizon Fios Router G3100", "Netgear Nighthawk M6 Hotspot", "TP-Link Archer AX73 Router",
        "Google Nest Wifi Pro", "Eero Pro 6E Mesh System", "Asus ROG Rapture WiFi 6E Router",
        "T-Mobile 5G Gateway", "Inseego MiFi X PRO 5G", "Linksys Velop AX4200 Mesh",
        "Arris Surfboard SB8200 Modem", "Motorola MB8600 Cable Modem", "Ubiquiti UniFi Dream Router",
    ],
    "Accessories": [
        "AirPods Pro (2nd gen)", "AirPods Max", "Apple MagSafe Charger", "Apple 20W USB-C Adapter",
        "Anker 65W USB-C GaN Charger", "Anker PowerCore 20K Battery", "Anker 3-in-1 MagSafe Stand",
        "Samsung 25W Travel Adapter", "Samsung Galaxy Buds 2 Pro", "Samsung 45W Super Fast Charger",
        "Spigen Tough Armor iPhone Case", "Spigen Glass Screen Protector", "OtterBox Defender Series Case",
        "Belkin BoostCharge MagSafe Stand", "Belkin USB-C Hub 7-in-1", "Logitech MX Master 3S Mouse",
        "Logitech MX Keys Wireless Keyboard", "JBL Tune 760NC Headphones", "Sony WH-1000XM5 Headphones",
        "Bose QuietComfort Earbuds II", "PopSocket Grip", "Mophie Wireless Charging Pad",
        "Nomad Sport Band Apple Watch", "Twelve South AirFly Pro", "Cable Matters USB-C to HDMI Cable",
    ],
}
CATEGORIES = list(PRODUCTS_BY_CATEGORY.keys())

REGIONS = ["North", "South", "East", "West"]
# Only statuses that imply a real shipped_date — keeps NO NULLs
ORDER_STATUSES = ["Shipped", "Delivered"]
ORDER_STATUS_WEIGHTS = [25, 75]

PAYMENT_METHODS = ["Credit Card", "Bank Transfer", "PayPal", "Cash"]
PAYMENT_METHOD_WEIGHTS = [55, 20, 20, 5]
# Only statuses that imply a real payment_date — keeps NO NULLs
PAYMENT_STATUSES = ["Paid", "Partial"]
PAYMENT_STATUS_WEIGHTS = [85, 15]

EMAIL_DOMAINS = ["gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "icloud.com", "proton.me", "company.com"]


def random_date():
    """Random date in [DATE_START, DATE_END] — last 3 years."""
    days = (DATE_END - DATE_START).days
    return DATE_START + timedelta(days=random.randint(0, days))


def random_phone():
    return f"+1-{random.randint(200,999)}-{random.randint(200,999)}-{random.randint(1000,9999)}"


# ---------- 1) customers ----------
print(f"Generating {NUM_CUSTOMERS:,} customers...")
customer_ids = []
customer_segment_map = {}

with open(os.path.join(OUT_DIR, "customers.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow([
        "customer_id", "first_name", "last_name", "email", "phone",
        "city", "country", "signup_date", "customer_segment", "is_active"
    ])
    used_emails = set()
    for cid in range(1, NUM_CUSTOMERS + 1):
        first = random.choice(FIRST_NAMES)
        last = random.choice(LAST_NAMES)
        # ensure unique email by appending cid
        email = f"{first.lower()}.{last.lower()}{cid}@{random.choice(EMAIL_DOMAINS)}"
        phone = random_phone()
        country = random.choice(COUNTRIES)
        city = random.choice(CITIES_BY_COUNTRY[country])
        signup = random_date().isoformat()
        segment = random.choices(SEGMENTS, weights=SEGMENT_WEIGHTS)[0]
        is_active = 1 if random.random() < 0.85 else 0
        w.writerow([cid, first, last, email, phone, city, country, signup, segment, is_active])
        customer_ids.append(cid)
        customer_segment_map[cid] = segment

# ---------- 2) orders ----------
print(f"Generating {NUM_ORDERS:,} orders...")
order_to_customer = {}
order_to_total = {}
order_to_date = {}

with open(os.path.join(OUT_DIR, "orders.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow([
        "order_id", "customer_id", "order_date", "shipped_date", "status",
        "product_name", "category", "quantity", "unit_price", "discount_pct", "region"
    ])
    for oid in range(1, NUM_ORDERS + 1):
        cid = random.choice(customer_ids)
        order_dt = random_date()
        status = random.choices(ORDER_STATUSES, weights=ORDER_STATUS_WEIGHTS)[0]
        if status in ("Shipped", "Delivered"):
            shipped = (order_dt + timedelta(days=random.randint(1, 7))).isoformat()
        else:
            shipped = ""
        category = random.choice(CATEGORIES)
        product = random.choice(PRODUCTS_BY_CATEGORY[category])
        qty = random.randint(1, 5)
        unit_price = round(random.uniform(9.99, 1999.99), 2)
        discount = random.choices(
            [0, 5, 10, 15, 20, 25, 30, 50],
            weights=[60, 10, 10, 5, 5, 4, 3, 3],
        )[0]
        region = random.choice(REGIONS)
        w.writerow([oid, cid, order_dt.isoformat(), shipped, status,
                    product, category, qty, f"{unit_price:.2f}",
                    f"{discount:.2f}", region])
        # save for billing generation
        net = round(qty * unit_price * (1 - discount / 100), 2)
        order_to_customer[oid] = cid
        order_to_total[oid] = net
        order_to_date[oid] = order_dt

# ---------- 3) billing ----------
print(f"Generating {NUM_BILLING:,} billing rows...")
order_ids = list(order_to_customer.keys())
random.shuffle(order_ids)
billed_orders = order_ids[:NUM_BILLING]

with open(os.path.join(OUT_DIR, "billing.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow([
        "billing_id", "order_id", "customer_id", "invoice_date", "due_date",
        "amount_due", "amount_paid", "payment_date", "payment_method", "payment_status"
    ])
    for bid, oid in enumerate(billed_orders, start=1):
        cid = order_to_customer[oid]
        amount_due = order_to_total[oid]
        invoice_dt = order_to_date[oid] + timedelta(days=random.randint(0, 2))
        due_dt = invoice_dt + timedelta(days=random.choice([15, 30, 45, 60]))
        status = random.choices(PAYMENT_STATUSES, weights=PAYMENT_STATUS_WEIGHTS)[0]
        if status == "Paid":
            amount_paid = amount_due
            pay_dt = (invoice_dt + timedelta(days=random.randint(1, 30))).isoformat()
        elif status == "Partial":
            amount_paid = round(amount_due * random.uniform(0.2, 0.8), 2)
            pay_dt = (invoice_dt + timedelta(days=random.randint(1, 60))).isoformat()
        elif status == "Overdue":
            amount_paid = round(amount_due * random.uniform(0, 0.3), 2)
            pay_dt = ""
        else:  # Pending
            amount_paid = 0.00
            pay_dt = ""
        method = random.choices(PAYMENT_METHODS, weights=PAYMENT_METHOD_WEIGHTS)[0]
        w.writerow([bid, oid, cid, invoice_dt.isoformat(), due_dt.isoformat(),
                    f"{amount_due:.2f}", f"{amount_paid:.2f}", pay_dt, method, status])

# ---------- summary ----------
print("\nDone! File sizes:")
total = 0
for fname in ("customers.csv", "orders.csv", "billing.csv"):
    path = os.path.join(OUT_DIR, fname)
    size_mb = os.path.getsize(path) / 1024 / 1024
    total += size_mb
    print(f"  {fname:<15} {size_mb:>7.2f} MB")
print(f"  {'TOTAL':<15} {total:>7.2f} MB")
