import sqlite3
DB_PATH = "chatbot.db"
# Connect Table
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
# Users table
    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        status TEXT DEFAULT 'inactive',
        role TEXT DEFAULT 'user'
    )
    """)
# Messages table
    c.execute("""
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        role TEXT,
        content TEXT,
        created_at TEXT,
        email TEXT NOT NULL

    )
    """)
    conn.commit()
    conn.close()

def save_user(username, email, role="user"):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO users (username, email, role) VALUES (?, ?, ?)",
              (username, email, role)) 
    conn.commit()
    conn.close()

def user_exists(username, email):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=? AND email=?", (username, email))
    user = c.fetchone()
    conn.close()
    return user is not None

def activate_user(email):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE users SET status='active' WHERE email=?", (email,))
    conn.commit()
    conn.close()

def is_active(email):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT status FROM users WHERE email=?", (email,))
    row = c.fetchone()
    conn.close()
    return bool(row and row[0] == 'active')

def get_all_users():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row 
    c = conn.cursor()
    c.execute("SELECT username, email, role, is_active FROM users")
    users = c.fetchall()
    conn.close()
    return [dict(u) for u in users]  

def save_message(email, role, content):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO messages (email, role, content) VALUES (?, ?, ?)", (email, role, content))
    conn.commit()
    conn.close()

def load_messages(email):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT role, content, created_at FROM messages WHERE email=? ORDER BY id ASC", (email,))
    msgs = c.fetchall()
    conn.close()
    return msgs

def user_exists(username, email):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=? AND email=?", (username, email))
    exists = c.fetchone() is not None
    conn.close()
    return exists

def is_active(email):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT status FROM users WHERE email=?", (email,))
    row = c.fetchone()
    conn.close()
    return row and row[0] == 'active'

def update_user_role(email, new_role):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE users SET role=? WHERE email=?", (new_role, email))
    conn.commit()
    conn.close()

def get_role(email):
    """Fetch role of a user based on their email."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT role FROM users WHERE email=?", (email,))
    row = c.fetchone()
    conn.close()
    if row:
        return row[0]
    else:
        return "user"   

def update_user_role(email, new_role): 
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor() 
    c.execute("UPDATE users SET role=? WHERE email=?", (new_role, email))
conn = sqlite3.connect("chatbot.db")
c = conn.cursor()
# Add missing columns safely
try:
    c.execute("ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'user'")
except:
    pass
try:
    c.execute("ALTER TABLE users ADD COLUMN is_active INTEGER DEFAULT 0")
except:
    pass
conn.commit()
conn.close()





