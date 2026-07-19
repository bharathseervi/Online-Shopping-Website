import sqlite3
import os

db_path = os.path.join('instance', 'ecommerce.db')
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

new_image_url = '/static/video/headphone.jpg'
product_name = 'Premium Wireless Headphones'

cursor.execute("UPDATE product SET image_url = ? WHERE name = ?", (new_image_url, product_name))
conn.commit()

if cursor.rowcount > 0:
    print(f"Successfully updated image for {product_name}")
else:
    print(f"Product {product_name} not found")

conn.close()
