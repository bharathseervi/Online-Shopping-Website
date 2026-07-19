import sqlite3
import os

db_path = os.path.join('instance', 'ecommerce.db')
if not os.path.exists(db_path):
    print(f"Database {db_path} does not exist. Skipping migration.")
    exit(0)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 1. Add columns to Order table
cols_to_add = [
    ('shipping_address', 'TEXT'),
    ('city', 'VARCHAR(50)'),
    ('zip_code', 'VARCHAR(20)')
]

for col_name, col_type in cols_to_add:
    try:
        cursor.execute(f"ALTER TABLE `order` ADD COLUMN {col_name} {col_type}")
        print(f"Added column {col_name} to table `order`.")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print(f"Column {col_name} already exists.")
        else:
            print(f"Error adding {col_name}: {e}")

# 2. Delete user "Bharath"
try:
    cursor.execute("DELETE FROM user WHERE username = ?", ('Bharath',))
    if cursor.rowcount > 0:
        print(f"Deleted user 'Bharath' (Rows affected: {cursor.rowcount}).")
    else:
        print("User 'Bharath' not found in database.")
except Exception as e:
    print(f"Error deleting user 'Bharath': {e}")

conn.commit()
conn.close()
print("Migration and cleanup completed.")
