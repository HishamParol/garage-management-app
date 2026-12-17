import sqlite3
import os

# Update this path if your database is in a subfolder (e.g., "database/burkin_auto.db")
db_path = "burkin_auto.db"

print(f"Checking database path: {os.path.abspath(db_path)}")
print(f"File exists on disk: {os.path.exists(db_path)}")

if os.path.exists(db_path):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # List all tables present in this database file
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    print("Tables found in this file:", [t[0] for t in tables])
    
    # Check specifically for job_cards
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='job_cards';")
    match = cursor.fetchone()
    
    if match:
        print("✅ Success: 'job_cards' table exists!")
        cursor.execute("SELECT COUNT(*) FROM job_cards;")
        count = cursor.fetchone()[0]
        print(f"Total rows in job_cards: {count}")
    else:
        print("❌ 'job_cards' table DOES NOT exist in this specific database file.")
        print("Tip: Check if your schema initializer needs to be run, or if the database is located in the 'database/' folder instead of the root folder.")
        
    conn.close()
else:
    print("❌ Error: Database file not found at this path.")