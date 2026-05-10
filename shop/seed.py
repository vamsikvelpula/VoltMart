import sqlite3
from database import DB_PATH, init_db

PRODUCTS = [
    # Smartphones
    ("iPhone 15 Pro", "Smartphones", 999.00, "6.1-inch Super Retina XDR display, A17 Pro chip, 128GB.", "https://via.placeholder.com/300x300?text=iPhone+15+Pro"),
    ("Samsung Galaxy S24 Ultra", "Smartphones", 1199.00, "6.8-inch QHD+ display, Snapdragon 8 Gen 3, 256GB.", "https://via.placeholder.com/300x300?text=Galaxy+S24"),
    ("Google Pixel 8", "Smartphones", 699.00, "6.2-inch OLED, Tensor G3, 128GB.", "https://via.placeholder.com/300x300?text=Pixel+8"),
    ("OnePlus 12", "Smartphones", 799.00, "6.82-inch LTPO AMOLED, Snapdragon 8 Gen 3, 256GB.", "https://via.placeholder.com/300x300?text=OnePlus+12"),

    # Laptops
    ("MacBook Pro 14\"", "Laptops", 1999.00, "M3 Pro chip, 18GB unified memory, 512GB SSD.", "https://via.placeholder.com/300x300?text=MacBook+Pro"),
    ("Dell XPS 15", "Laptops", 1799.00, "Intel Core i7, 16GB RAM, 512GB SSD, 15.6-inch OLED.", "https://via.placeholder.com/300x300?text=Dell+XPS+15"),
    ("Lenovo ThinkPad X1 Carbon", "Laptops", 1599.00, "Intel Core i7, 16GB RAM, 1TB SSD, 14-inch.", "https://via.placeholder.com/300x300?text=ThinkPad+X1"),
    ("HP Spectre x360", "Laptops", 1399.00, "Intel Core i7, 16GB RAM, 1TB SSD, 13.5-inch convertible.", "https://via.placeholder.com/300x300?text=HP+Spectre"),

    # Accessories
    ("AirPods Pro (2nd gen)", "Accessories", 249.00, "Active noise cancellation, USB-C charging case.", "https://via.placeholder.com/300x300?text=AirPods+Pro"),
    ("Anker 65W USB-C Charger", "Accessories", 39.99, "Compact GaN charger with foldable plug.", "https://via.placeholder.com/300x300?text=Anker+Charger"),
    ("Samsung 25W Travel Adapter", "Accessories", 19.99, "Super-fast charging compatible.", "https://via.placeholder.com/300x300?text=Samsung+Charger"),
    ("Spigen Tough Armor Case", "Accessories", 24.99, "Drop-tested protective case for various phones.", "https://via.placeholder.com/300x300?text=Phone+Case"),
    ("Logitech MX Master 3S", "Accessories", 99.99, "Wireless performance mouse, 8K DPI.", "https://via.placeholder.com/300x300?text=MX+Master+3S"),

    # Internet plans
    ("Home Internet 100 Mbps", "Internet", 50.00, "Reliable 100 Mbps for streaming and browsing. No contract.", "https://via.placeholder.com/300x300?text=Internet+100"),
    ("Home Internet 500 Mbps", "Internet", 70.00, "Fiber 500 Mbps for households with multiple devices.", "https://via.placeholder.com/300x300?text=Internet+500"),
    ("Home Internet 1 Gbps", "Internet", 90.00, "Gigabit fiber for power users and large homes.", "https://via.placeholder.com/300x300?text=Internet+1G"),
    ("5G Mobile Hotspot Plan", "Internet", 50.00, "Unlimited 5G data on the go.", "https://via.placeholder.com/300x300?text=5G+Hotspot"),
]


def seed():
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM products")
    if cur.fetchone()[0] > 0:
        print("Products already seeded — skipping.")
        conn.close()
        return
    cur.executemany(
        "INSERT INTO products (name, category, price, description, image_url) VALUES (?, ?, ?, ?, ?)",
        PRODUCTS,
    )
    conn.commit()
    print(f"Seeded {len(PRODUCTS)} products.")
    conn.close()


if __name__ == "__main__":
    seed()
