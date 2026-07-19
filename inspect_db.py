import sqlite3
import os

# Connect to the database
db_path = os.path.join('instance', 'ecommerce.db')
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Get all tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = cursor.fetchall()

output_file = 'database_verified.txt'

with open(output_file, 'w', encoding='utf-8') as f:
    f.write(f"DATABASE CONTENT DUMP: {db_path}\n")
    f.write("="*50 + "\n\n")
    
    for table_name in tables:
        table = table_name[0]
        if table == 'sqlite_sequence': continue # Skip internal table
        
        f.write(f"TABLE: {table}\n")
        f.write("-" * (len(table) + 7) + "\n")
        
        # Get columns
        cursor.execute(f"PRAGMA table_info(`{table}`)")
        columns = [col[1] for col in cursor.fetchall()]
        f.write(f"Columns: {', '.join(columns)}\n")
        
        # Get rows
        cursor.execute(f"SELECT * FROM `{table}`")
        rows = cursor.fetchall()
        
        if not rows:
            f.write("(No data)\n")
        else:
            for row in rows:
                f.write(str(row) + "\n")
        
        f.write("\n" + "="*50 + "\n\n")

conn.close()
print(f"Database dumped to {output_file}")
