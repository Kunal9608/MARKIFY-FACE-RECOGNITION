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
            name TEXT NOT NULL,
            employee_code TEXT UNIQUE NOT NULL,
            dob TEXT NOT NULL,
            role TEXT,
            salary REAL,
            aadhaar TEXT,
            contact TEXT,
            email TEXT,
            face_encoding BLOB,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Attendance Table
    c.execute('''
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            staff_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            status TEXT NOT NULL, 
            late_duration TEXT,
            confidence REAL,
            FOREIGN KEY (staff_id) REFERENCES staff (id)
        )
    ''')

    # Insert default admin and settings if empty
    from werkzeug.security import generate_password_hash
    c.execute("SELECT id FROM admin WHERE username='admin'")
    if not c.fetchone():
        c.execute("INSERT INTO admin (username, password) VALUES (?, ?)", 
                  ('admin', generate_password_hash('admin123')))
    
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
