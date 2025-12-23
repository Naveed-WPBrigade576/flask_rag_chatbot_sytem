import sqlite3
from datetime import datetime
DB_PATH = "chatbot.db"
# build connection with database (chatbot.db)
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
# Users table
    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE
            CHECK(email LIKE '%_@_%._%'),  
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
# save new user info in user table of chatbot.db
def save_user(username, email, role="user", status="inactive"):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO users (username, email, role, status) VALUES (?, ?, ?, ?)",
              (username, email, role, status)) 
    conn.commit()
    conn.close()
# check if user info already exists in user table of chatbot.db
def user_exists(username, email):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=? AND email=?", (username, email))
    user = c.fetchone()
    conn.close()
    return user is not None
# activate of login user/admin in user table of chatbot.db
def is_active(email):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT status FROM users WHERE email=?", (email,))
    row = c.fetchone()
    conn.close()
    return bool(row and row[0] == 'active')
# delete record of user in user table of chatbot.db
def delete_user(email):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM users WHERE email=?", (email,))
    conn.commit()
    conn.close()
# update user status in user table of chatbot.db
def update_user_status(email, status):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE users SET status=? WHERE email=?", (status, email))
    conn.commit()
    conn.close()

# update role of user in user table of chatbot.db
def update_user_role(email, new_role):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE users SET role=? WHERE email=?", (new_role, email))
    conn.commit()
    conn.close()

# get all users info from user table of chatbot.db for show in admin dashboard page
def get_all_users():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row 
    c = conn.cursor()
    c.execute("SELECT username, email, role, status FROM users")
    users = c.fetchall()
    conn.close()
    return [dict(u) for u in users] 
 
# save chat message in messages table of chatbot.db when user conversation with chatbot
def save_message(email, role, content):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    username = "ChatBot"
    if role == 'user':
        c.execute("SELECT username FROM users WHERE email=?", (email,))
        row = c.fetchone()
        if row:
            username = row[0]
        else:
            username = "Unknown"
            
    c.execute("INSERT INTO messages (email, role, content, username, created_at) VALUES (?, ?, ?, ?, ?)", 
              (email, role, content, username, created_at))
    conn.commit()
    conn.close()

# delete all record from message table of chatbot.db when user logout 
def delete_messages(email):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM messages WHERE email=?", (email,))
    conn.commit()
    conn.close()
# load all record from message table of chatbot.db and show in chat page 
def load_messages(email):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT role, content, created_at FROM messages WHERE email=? ORDER BY id ASC", (email,))
    msgs = c.fetchall()
    conn.close()
    return msgs
# fetch role of user from user table of chatbot.db for permission check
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








