import os
import sqlite3

# =============================================================================
# 🔐 DEFAULT CREDENTIAL CONFIGURATION
# =============================================================================
USERNAME = "Hisham"
PASSWORD = "9562266806"
# =============================================================================

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "database", "burkin_auto.db")

def get_connection():
    """Returns a connection to the SQLite database[cite: 10]."""
    return sqlite3.connect(DB_PATH)

def init_cred_table():
    """Initializes the cred table and inserts the default user if the username does not exist[cite: 10]."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cred (
            username TEXT PRIMARY KEY,
            password TEXT NOT NULL
        );
    """)
    
    # Insert only if the username does not already exist
    cursor.execute("""
        INSERT OR IGNORE INTO cred (username, password) VALUES (?, ?);
    """, (USERNAME, PASSWORD))
    
    conn.commit()
    conn.close()

def verify_credentials(username, password):
    """Verifies username and password against the cred table[cite: 10]."""
    init_cred_table()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM cred WHERE username = ? AND password = ?;", (username, password))
    user = cursor.fetchone()
    conn.close()
    return user is not None

def add_or_update_credential(username, password):
    """Adds a new username/password or updates the password if username exists[cite: 10]."""
    init_cred_table()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO cred (username, password) VALUES (?, ?)
        ON CONFLICT(username) DO UPDATE SET password = excluded.password;
    """, (username, password))
    conn.commit()
    conn.close()
    return True