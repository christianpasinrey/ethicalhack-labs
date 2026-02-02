"""Initialize SQLite databases for challenges that don't use MySQL."""
import sqlite3
import hashlib
import json
import os

DB_DIR = os.path.join(os.path.dirname(__file__), 'data')
os.makedirs(DB_DIR, exist_ok=True)

# --- Auth Challenge DB ---
auth_db = os.path.join(DB_DIR, 'auth.db')
conn = sqlite3.connect(auth_db)
c = conn.cursor()
c.execute('''CREATE TABLE IF NOT EXISTS auth_users (
    id INTEGER PRIMARY KEY,
    username TEXT UNIQUE,
    password_hash TEXT,
    role TEXT DEFAULT 'user',
    flag TEXT
)''')

users = [
    ('guest', hashlib.md5(b'guest').hexdigest(), 'user', None),
    ('admin', hashlib.md5(b'Adm1nP@ssw0rd!').hexdigest(), 'admin', 'FLAG{br0k3n_4uth_byp4ss3d}'),
    ('operator', hashlib.md5(b'0per4t0r').hexdigest(), 'operator', None),
]
for u in users:
    c.execute('INSERT OR IGNORE INTO auth_users (username, password_hash, role, flag) VALUES (?,?,?,?)', u)
conn.commit()
conn.close()

# --- IDOR Challenge DB ---
idor_db = os.path.join(DB_DIR, 'idor.db')
conn = sqlite3.connect(idor_db)
c = conn.cursor()
c.execute('''CREATE TABLE IF NOT EXISTS profiles (
    id INTEGER PRIMARY KEY,
    username TEXT,
    email TEXT,
    bio TEXT,
    secret TEXT,
    is_private INTEGER DEFAULT 0
)''')

profiles = [
    (1, 'publicuser', 'public@hacklab.local', 'I am a public user', 'Nothing secret here', 0),
    (2, 'john_doe', 'john@hacklab.local', 'Just a regular user', 'My wifi password is: Passw0rd!', 1),
    (3, 'jane_admin', 'jane@hacklab.local', 'System administrator', 'FLAG{1d0r_4cc3ss_c0ntr0l_f41l}', 1),
    (4, 'bob_dev', 'bob@hacklab.local', 'Developer', 'API Key: sk-1234567890abcdef', 1),
    (5, 'secret_user', 'secret@hacklab.local', 'Hidden user', 'FLAG{3num3r4t10n_1s_k3y}', 1),
]
for p in profiles:
    c.execute('INSERT OR IGNORE INTO profiles (id, username, email, bio, secret, is_private) VALUES (?,?,?,?,?,?)', p)
conn.commit()
conn.close()

# --- Path Traversal: Create some "sensitive" files ---
secrets_dir = os.path.join(DB_DIR, 'secrets')
os.makedirs(secrets_dir, exist_ok=True)

with open(os.path.join(secrets_dir, 'flag.txt'), 'w') as f:
    f.write('FLAG{p4th_tr4v3rs4l_t0_r00t}\n')

with open(os.path.join(secrets_dir, 'credentials.txt'), 'w') as f:
    f.write('root:toor\nadmin:admin123\nbackup:FLAG{d1r3ct0ry_tr4v3rs4l_w1n}\n')

with open(os.path.join(secrets_dir, 'config.ini'), 'w') as f:
    f.write('[database]\nhost=10.10.10.3\nuser=root\npassword=FLAG{s3ns1t1v3_f1l3_3xp0s3d}\n')

print("[+] All databases and challenge files initialized successfully!")
