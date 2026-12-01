import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(__file__), 'database.db')

def init_db():
    print("Initializing Database at", DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Admin Table
    c.execute('''
        CREATE TABLE IF NOT EXISTS admin (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            email TEXT
        )
    ''')
    
    # Settings Table
    c.execute('''
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    ''')

    # Staff Table
    c.execute('''
        CREATE TABLE IF NOT EXISTS staff (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id TEXT NOT NULL DEFAULT 'default',
            name TEXT NOT NULL,
            employee_code TEXT NOT NULL,
            dob TEXT NOT NULL,
            role TEXT,
            salary TEXT,
            aadhaar TEXT,
            contact TEXT,
            email TEXT,
            face_encoding BLOB,
            contact_hash TEXT,
            aadhaar_hash TEXT,
            email_hash TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(tenant_id, employee_code)
        )
    ''')

    # Attendance Table
    c.execute('''
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id TEXT NOT NULL DEFAULT 'default',
            staff_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            status TEXT NOT NULL, 
            late_duration TEXT,
            confidence REAL,
            FOREIGN KEY (staff_id) REFERENCES staff (id)
        )
    ''')

    # Multi-Client API Keys Table
    c.execute('''
        CREATE TABLE IF NOT EXISTS api_keys (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_name TEXT NOT NULL,
            tenant_id TEXT UNIQUE NOT NULL,
            key_prefix TEXT NOT NULL,
            key_hash TEXT UNIQUE NOT NULL,
            scopes TEXT NOT NULL DEFAULT 'mark,attendance:read,staff:read,staff:write,reports:read',
            office_time TEXT NOT NULL DEFAULT '09:00',
            server_status TEXT NOT NULL DEFAULT 'online',
            is_active INTEGER NOT NULL DEFAULT 1,
            last_used_at TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Insert default admin and settings if empty
    from werkzeug.security import generate_password_hash
    from dotenv import load_dotenv
    import secrets as _secrets
    load_dotenv()
    c.execute("SELECT id FROM admin WHERE username='admin'")
    if not c.fetchone():
        default_pwd = os.getenv("ADMIN_DEFAULT_PASSWORD")
        if not default_pwd:
            default_pwd = _secrets.token_urlsafe(12)
            print(f"[INIT] Generated one-time admin password for 'admin': {default_pwd}")
        c.execute("INSERT INTO admin (username, password) VALUES (?, ?)",
                  ('admin', generate_password_hash(default_pwd)))
    
    c.execute("SELECT key FROM settings WHERE key='office_time'")
    if not c.fetchone():
        c.execute("INSERT INTO settings (key, value) VALUES ('office_time', '09:00')")
        c.execute("INSERT INTO settings (key, value) VALUES ('camera_mode', 'auto')")
        c.execute("INSERT INTO settings (key, value) VALUES ('server_status', 'online')")

    conn.commit()
    conn.close()
    print("Database initialized successfully.")

if __name__ == '__main__':
    init_db()
