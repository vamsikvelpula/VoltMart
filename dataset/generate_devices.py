"""
Generate the device catalog (~60+ MB total) across 4 related tables.

Tables:
  device       — master catalog (every device has one row here)
  smartphones  — extra fields for category=Smartphones devices
  laptops      — extra fields for category=Laptops devices
  accessories  — extra fields for category=Accessories devices

NO NULLs: every column has a non-empty value.
Primary keys + foreign keys: smartphones/laptops/accessories.device_id → device.device_id
"""
import csv
import os
import random
from datetime import date, timedelta

random.seed(2026)
OUT_DIR = os.path.dirname(os.path.abspath(__file__))

# Row counts — sized to comfortably exceed 60 MB total
NUM_SMARTPHONES = 110_000
NUM_LAPTOPS = 80_000
NUM_ACCESSORIES = 140_000
NUM_DEVICES = NUM_SMARTPHONES + NUM_LAPTOPS + NUM_ACCESSORIES

# 3-year window (today is 2026-05-09)
DATE_START = date(2023, 5, 9)
DATE_END = date(2026, 5, 9)

# ───────────────────── Brand catalog per category ─────────────────────
SMARTPHONE_BRANDS = ["Apple", "Samsung", "Google", "OnePlus", "Xiaomi", "Sony", "Asus", "Motorola", "Nothing", "Honor"]
SMARTPHONE_MODELS = {
    "Apple": ["iPhone 15 Pro", "iPhone 15", "iPhone 14 Pro Max", "iPhone 14", "iPhone SE 3", "iPhone 13 Pro"],
    "Samsung": ["Galaxy S24 Ultra", "Galaxy S24", "Galaxy S23", "Galaxy A54", "Galaxy Z Flip 5", "Galaxy Z Fold 5", "Galaxy A34"],
    "Google": ["Pixel 8 Pro", "Pixel 8", "Pixel 7a", "Pixel Fold", "Pixel 7"],
    "OnePlus": ["OnePlus 12", "OnePlus 11", "OnePlus Nord 3", "OnePlus 10T"],
    "Xiaomi": ["14 Pro", "Redmi Note 13", "Mi 13 Ultra", "Poco F5"],
    "Sony": ["Xperia 1 V", "Xperia 5 V", "Xperia 10 V"],
    "Asus": ["ROG Phone 7", "Zenfone 10"],
    "Motorola": ["Edge 40", "Razr 40 Ultra", "Moto G84"],
    "Nothing": ["Phone 2", "Phone 1"],
    "Honor": ["Magic 6 Pro", "Magic V2", "Honor 90"],
}

LAPTOP_BRANDS = ["Apple", "Dell", "HP", "Lenovo", "Asus", "Acer", "Razer", "Microsoft", "MSI", "Samsung"]
LAPTOP_MODELS = {
    "Apple": ["MacBook Pro 14", "MacBook Pro 16", "MacBook Air 13", "MacBook Air 15"],
    "Dell": ["XPS 13", "XPS 15", "XPS 17", "Inspiron 14", "Latitude 7440"],
    "HP": ["Spectre x360 14", "Pavilion 15", "Envy 13", "EliteBook 840", "Omen 16"],
    "Lenovo": ["ThinkPad X1 Carbon", "ThinkPad T14", "Yoga Slim 7", "Legion Pro 7", "IdeaPad 5"],
    "Asus": ["ZenBook 14 OLED", "ROG Zephyrus G14", "TUF Gaming A15", "Vivobook S15"],
    "Acer": ["Swift 5", "Predator Helios 16", "Aspire 5"],
    "Razer": ["Blade 14", "Blade 16", "Book 13"],
    "Microsoft": ["Surface Laptop 5", "Surface Pro 9", "Surface Studio Laptop"],
    "MSI": ["Stealth 14", "Raider GE78", "Modern 15"],
    "Samsung": ["Galaxy Book4 Pro", "Galaxy Book3 Ultra"],
}

ACCESSORY_TYPES = ["Earbuds", "Headphones", "Charger", "Cable", "Case", "Screen Protector", "Mouse", "Keyboard", "Hub", "Stand", "Power Bank", "Smartwatch Band"]
ACCESSORY_BRANDS = ["Apple", "Samsung", "Anker", "Belkin", "Logitech", "Spigen", "OtterBox", "JBL", "Bose", "Sony", "Sennheiser", "Mophie", "Nomad", "PopSocket", "Cable Matters", "Twelve South", "UGREEN", "Baseus", "Aukey"]
ACCESSORY_MODELS = {
    "Earbuds": ["Pro Buds 2", "Active Buds", "Sport Buds", "Studio Buds", "Lite Buds"],
    "Headphones": ["Studio 5", "QC Ultra", "WH-X10", "Tune 760NC", "Solo Pro"],
    "Charger": ["65W GaN", "30W USB-C", "20W Adapter", "100W Pro", "45W Super Fast"],
    "Cable": ["USB-C to Lightning 1m", "USB-C to USB-C 2m", "HDMI 2.1 1m", "USB-C to HDMI 1.5m"],
    "Case": ["Tough Armor", "Defender Pro", "Slim Fit", "Wallet Folio", "Clear Hybrid"],
    "Screen Protector": ["Tempered Glass 2-pack", "Privacy Shield", "Anti-Glare Film"],
    "Mouse": ["MX Master 3S", "Pro Click Mini", "Ergo Vertical", "Lift Wireless"],
    "Keyboard": ["MX Keys", "Magic Keyboard", "Mechanical TKL", "Folio Keyboard"],
    "Hub": ["7-in-1 USB-C Hub", "11-in-1 Dock", "4-in-1 HDMI Hub"],
    "Stand": ["MagSafe Stand", "Foldable Phone Stand", "Aluminum Tablet Stand", "3-in-1 Charging Stand"],
    "Power Bank": ["PowerCore 20K", "MagSafe Battery Pack", "PowerCore Slim 10K", "PowerHouse 100W"],
    "Smartwatch Band": ["Sport Loop", "Milanese Band", "Leather Strap", "Solo Loop", "Nylon Band"],
}

COLORS = ["Black", "Silver", "Gold", "Space Gray", "White", "Midnight Blue", "Rose Gold", "Graphite", "Titanium", "Forest Green", "Deep Purple", "Red", "Yellow"]
COUNTRIES_OF_ORIGIN = ["China", "Vietnam", "India", "South Korea", "Taiwan", "USA", "Japan", "Mexico", "Malaysia", "Thailand"]
SHIPPING_REGIONS = ["North America", "Europe", "Asia Pacific", "Latin America", "Middle East", "Africa"]
WARRANTY_OPTIONS = [12, 12, 12, 24, 24, 36]

PHONE_OS = ["iOS", "Android"]
LAPTOP_OS = ["macOS", "Windows 11", "Windows 11 Pro", "ChromeOS", "Ubuntu"]
PHONE_PROCESSORS = ["A17 Pro", "A16 Bionic", "A15 Bionic", "Snapdragon 8 Gen 3", "Snapdragon 8 Gen 2", "Tensor G3", "Tensor G2", "Dimensity 9300", "Exynos 2400"]
LAPTOP_PROCESSORS = ["Apple M3 Pro", "Apple M3", "Apple M2 Pro", "Apple M2", "Intel Core i9-13900H", "Intel Core i7-13700H", "Intel Core i5-1340P", "AMD Ryzen 9 7945HX", "AMD Ryzen 7 7840U", "AMD Ryzen 5 7640U"]
LAPTOP_GPUS = ["Apple Integrated", "Intel Iris Xe", "NVIDIA RTX 4090", "NVIDIA RTX 4070", "NVIDIA RTX 4060", "NVIDIA RTX 4050", "AMD Radeon 780M", "AMD Radeon RX 7600M"]
SIM_TYPES = ["Single SIM", "Dual SIM", "eSIM", "Dual eSIM"]
IP_RATINGS = ["IP54", "IP65", "IP67", "IP68", "IPX4"]
MATERIALS = ["Plastic", "Aluminum", "Silicone", "Leather", "TPU", "Glass", "Stainless Steel", "Carbon Fiber", "Titanium", "Nylon"]
PACKAGE_CONTENTS = ["Device + Manual", "Device + Cable + Manual", "Device + Adapter + Cable", "Device + Carrying Case", "Device + Stand + Manual"]


def random_date_in_range():
    days = (DATE_END - DATE_START).days
    return DATE_START + timedelta(days=random.randint(0, days))


# ──────────────────── Build category → list of device_ids ────────────────────
device_assignments = (
    [(i, "Smartphones") for i in range(1, NUM_SMARTPHONES + 1)]
    + [(i, "Laptops") for i in range(NUM_SMARTPHONES + 1, NUM_SMARTPHONES + NUM_LAPTOPS + 1)]
    + [(i, "Accessories") for i in range(NUM_SMARTPHONES + NUM_LAPTOPS + 1, NUM_DEVICES + 1)]
)
random.shuffle(device_assignments)


# ──────────────────────────── 1) device.csv ────────────────────────────
print(f"Generating {NUM_DEVICES:,} devices (master catalog)...")
device_meta = {}  # device_id -> (category, brand, model, base_price)
with open(os.path.join(OUT_DIR, "device.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow([
        "device_id", "category", "brand", "model_name", "sku",
        "base_price", "launch_date", "in_stock", "weight_grams",
        "color", "warranty_months", "country_of_origin", "shipping_region", "is_available"
    ])
    for did, category in device_assignments:
        if category == "Smartphones":
            brand = random.choice(SMARTPHONE_BRANDS)
            model = random.choice(SMARTPHONE_MODELS[brand])
            base_price = round(random.uniform(199.0, 1599.0), 2)
            weight = random.randint(150, 240)
        elif category == "Laptops":
            brand = random.choice(LAPTOP_BRANDS)
            model = random.choice(LAPTOP_MODELS[brand])
            base_price = round(random.uniform(699.0, 3999.0), 2)
            weight = random.randint(900, 2800)
        else:  # Accessories
            atype = random.choice(ACCESSORY_TYPES)
            brand = random.choice(ACCESSORY_BRANDS)
            model = f"{random.choice(ACCESSORY_MODELS[atype])} ({atype})"
            base_price = round(random.uniform(9.99, 499.0), 2)
            weight = random.randint(20, 800)
        sku = f"VM-{category[:3].upper()}-{did:07d}"
        launch = random_date_in_range().isoformat()
        in_stock = random.randint(0, 5000)
        color = random.choice(COLORS)
        warranty = random.choice(WARRANTY_OPTIONS)
        origin = random.choice(COUNTRIES_OF_ORIGIN)
        region = random.choice(SHIPPING_REGIONS)
        is_avail = 1 if random.random() < 0.92 else 0
        w.writerow([did, category, brand, model, sku, f"{base_price:.2f}", launch,
                    in_stock, weight, color, warranty, origin, region, is_avail])
        device_meta[did] = (category, brand, model, base_price)


# ──────────────────────────── 2) smartphones.csv ────────────────────────────
print(f"Generating smartphones.csv...")
with open(os.path.join(OUT_DIR, "smartphones.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow([
        "smartphone_id", "device_id", "screen_size_inches", "ram_gb", "storage_gb",
        "battery_mah", "rear_camera_mp", "front_camera_mp", "os", "os_version",
        "network_5g", "refresh_rate_hz", "ip_rating", "processor", "sim_type", "fast_charging_w"
    ])
    sid = 0
    for did, meta in device_meta.items():
        category, brand, _, _ = meta
        if category != "Smartphones":
            continue
        sid += 1
        screen = round(random.uniform(5.4, 6.9), 1)
        ram = random.choice([4, 6, 8, 12, 16])
        storage = random.choice([64, 128, 256, 512, 1024])
        battery = random.randint(2800, 5500)
        rear_cam = random.choice([12, 48, 50, 64, 108, 200])
        front_cam = random.choice([8, 10, 12, 16, 32])
        os_name = "iOS" if brand == "Apple" else "Android"
        os_ver = random.choice(["17.4", "17.3", "16.6"]) if os_name == "iOS" else random.choice(["14", "13", "12"])
        is_5g = 1 if random.random() < 0.85 else 0
        refresh = random.choice([60, 90, 120, 144])
        ip = random.choice(IP_RATINGS)
        cpu = random.choice(PHONE_PROCESSORS)
        sim = random.choice(SIM_TYPES)
        fast_charge = random.choice([20, 25, 30, 45, 65, 80, 100, 120])
        w.writerow([sid, did, f"{screen:.1f}", ram, storage, battery, rear_cam,
                    front_cam, os_name, os_ver, is_5g, refresh, ip, cpu, sim, fast_charge])


# ──────────────────────────── 3) laptops.csv ────────────────────────────
print(f"Generating laptops.csv...")
with open(os.path.join(OUT_DIR, "laptops.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow([
        "laptop_id", "device_id", "screen_size_inches", "processor", "ram_gb",
        "storage_gb", "gpu", "battery_hours", "weight_kg", "os",
        "usb_c_ports", "usb_a_ports", "keyboard_backlight", "touchscreen", "form_factor"
    ])
    lid = 0
    for did, meta in device_meta.items():
        category, brand, _, _ = meta
        if category != "Laptops":
            continue
        lid += 1
        screen = round(random.uniform(11.0, 17.3), 1)
        cpu = random.choice(LAPTOP_PROCESSORS) if brand != "Apple" else random.choice(["Apple M3 Pro", "Apple M3", "Apple M2 Pro", "Apple M2"])
        ram = random.choice([8, 16, 18, 32, 36, 64, 96])
        storage = random.choice([256, 512, 1024, 2048])
        gpu = random.choice(LAPTOP_GPUS) if brand != "Apple" else "Apple Integrated"
        battery_hrs = round(random.uniform(4.5, 22.0), 1)
        weight = round(random.uniform(0.9, 3.2), 2)
        os_name = "macOS" if brand == "Apple" else random.choice(["Windows 11", "Windows 11 Pro", "ChromeOS"])
        usb_c = random.randint(1, 4)
        usb_a = random.randint(0, 3)
        backlit = 1 if random.random() < 0.85 else 0
        touch = 1 if random.random() < 0.30 else 0
        form = random.choice(["Clamshell", "Convertible 2-in-1", "Detachable"])
        w.writerow([lid, did, f"{screen:.1f}", cpu, ram, storage, gpu,
                    f"{battery_hrs:.1f}", f"{weight:.2f}", os_name,
                    usb_c, usb_a, backlit, touch, form])


# ──────────────────────────── 4) accessories.csv ────────────────────────────
print(f"Generating accessories.csv...")
with open(os.path.join(OUT_DIR, "accessories.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow([
        "accessory_id", "device_id", "accessory_type", "compatibility", "color",
        "material", "wireless", "power_watts", "length_meters", "package_contents",
        "rating_avg", "review_count"
    ])
    aid = 0
    for did, meta in device_meta.items():
        category, brand, model, _ = meta
        if category != "Accessories":
            continue
        aid += 1
        # Infer accessory type from model name if possible
        atype = next((t for t in ACCESSORY_TYPES if t in model), random.choice(ACCESSORY_TYPES))
        compat = random.choice(["iPhone", "Samsung Galaxy", "Universal", "MacBook", "iPad", "Pixel", "All Android", "Apple Watch", "Windows Laptop"])
        color = random.choice(COLORS)
        material = random.choice(MATERIALS)
        wireless = 1 if atype in ("Earbuds", "Headphones", "Mouse", "Keyboard") and random.random() < 0.85 else (1 if random.random() < 0.10 else 0)
        if atype == "Charger" or atype == "Power Bank":
            watts = random.choice([5, 18, 20, 30, 45, 65, 100])
        else:
            watts = random.choice([0, 5, 10, 15])  # 0 = N/A but stored as integer (no NULL)
        length = round(random.uniform(0.0, 3.0), 2)
        contents = random.choice(PACKAGE_CONTENTS)
        rating = round(random.uniform(3.0, 5.0), 1)
        reviews = random.randint(0, 25000)
        w.writerow([aid, did, atype, compat, color, material, wireless,
                    watts, f"{length:.2f}", contents, f"{rating:.1f}", reviews])


# ──────────────────────────── summary ────────────────────────────
print("\nDone! File sizes:")
total = 0
for fname in ("device.csv", "smartphones.csv", "laptops.csv", "accessories.csv"):
    path = os.path.join(OUT_DIR, fname)
    size_mb = os.path.getsize(path) / 1024 / 1024
    total += size_mb
    print(f"  {fname:<18} {size_mb:>7.2f} MB")
print(f"  {'TOTAL':<18} {total:>7.2f} MB")
