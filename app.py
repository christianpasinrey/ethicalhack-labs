"""
EthicalHack Labs - Vulnerable Web Application for Ethical Hacking Practice
WARNING: This application is INTENTIONALLY VULNERABLE.
         DO NOT deploy in production. Use only in isolated environments.
"""
import os
import sqlite3
import hashlib
import subprocess
import jwt
import json
import base64
import time
from functools import wraps
from flask import (
    Flask, render_template, request, redirect, url_for,
    session, jsonify, make_response, send_file, abort
)
import mysql.connector

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'supersecretkey_changeme')
app.config['TEMPLATES_AUTO_RELOAD'] = True

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
JWT_SECRET = 'jwt_weak_secret_123'

# ============================================================
# HELPERS
# ============================================================

def get_mysql_connection():
    """Get MySQL connection for SQL injection challenges."""
    try:
        return mysql.connector.connect(
            host=os.environ.get('DB_HOST', 'db'),
            user=os.environ.get('DB_USER', 'hackuser'),
            password=os.environ.get('DB_PASS', 'hackpassword'),
            database='hacklab'
        )
    except Exception:
        return None

def get_sqlite_connection(db_name):
    """Get SQLite connection."""
    db_path = os.path.join(DATA_DIR, db_name)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

# Challenge metadata
CHALLENGES = [
    {
        'id': 'sqli',
        'name': 'SQL Injection',
        'difficulty': 'Easy',
        'difficulty_color': '#28a745',
        'category': 'Web',
        'description': 'Exploit SQL injection vulnerabilities to extract hidden data from the database.',
        'url': '/challenge/sqli',
        'objectives': [
            'Bypass the login form',
            'Extract all usernames and passwords',
            'Find the hidden flags in the database',
            'Dump the secret_credentials table'
        ],
        'hints': [
            'Try classic SQL injection payloads in the login form',
            'UNION SELECT can help you see other tables',
            'information_schema.tables lists all tables'
        ],
        'flags': 3,
        'icon': '💉'
    },
    {
        'id': 'xss',
        'name': 'Cross-Site Scripting (XSS)',
        'difficulty': 'Easy',
        'difficulty_color': '#28a745',
        'category': 'Web',
        'description': 'Find and exploit XSS vulnerabilities to execute JavaScript in the browser.',
        'url': '/challenge/xss',
        'objectives': [
            'Trigger a reflected XSS via the search parameter',
            'Store a persistent XSS in the guestbook',
            'Steal the admin cookie using XSS',
            'Bypass the basic XSS filter'
        ],
        'hints': [
            'Check for reflected input in the search feature',
            'The guestbook does not sanitize HTML',
            'Try different event handlers if <script> is filtered'
        ],
        'flags': 2,
        'icon': '🔓'
    },
    {
        'id': 'cmdi',
        'name': 'Command Injection',
        'difficulty': 'Medium',
        'difficulty_color': '#ffc107',
        'category': 'System',
        'description': 'Exploit OS command injection to execute arbitrary commands on the server.',
        'url': '/challenge/cmdi',
        'objectives': [
            'Execute arbitrary commands through the ping utility',
            'Read the contents of /etc/passwd',
            'Find and read the flag file',
            'Achieve a reverse shell (bonus)'
        ],
        'hints': [
            'Command separators: ;, |, &&, ||',
            'Try chaining commands with the ping input',
            'Backticks and $() can also execute commands'
        ],
        'flags': 2,
        'icon': '⌨️'
    },
    {
        'id': 'auth',
        'name': 'Broken Authentication',
        'difficulty': 'Medium',
        'difficulty_color': '#ffc107',
        'category': 'Web',
        'description': 'Bypass authentication mechanisms using weak tokens, JWT flaws, and session manipulation.',
        'url': '/challenge/auth',
        'objectives': [
            'Login as admin without knowing the password',
            'Forge a valid JWT token with admin privileges',
            'Exploit the password reset mechanism',
            'Find the flag in the admin panel'
        ],
        'hints': [
            'JWT tokens might use weak secrets or the "none" algorithm',
            'Check cookies for session information',
            'The password reset token might be predictable'
        ],
        'flags': 2,
        'icon': '🔐'
    },
    {
        'id': 'traversal',
        'name': 'Path Traversal',
        'difficulty': 'Easy',
        'difficulty_color': '#28a745',
        'category': 'Web',
        'description': 'Exploit directory traversal to read sensitive files outside the web root.',
        'url': '/challenge/traversal',
        'objectives': [
            'Read files outside the intended directory',
            'Access /etc/passwd on the server',
            'Find the hidden flag files',
            'Access the application source code'
        ],
        'hints': [
            'Try ../ sequences in the filename parameter',
            'URL encoding might bypass filters',
            'Double encoding: %252e%252e%252f'
        ],
        'flags': 2,
        'icon': '📂'
    },
    {
        'id': 'idor',
        'name': 'IDOR',
        'difficulty': 'Easy',
        'difficulty_color': '#28a745',
        'category': 'Web',
        'description': 'Exploit Insecure Direct Object References to access unauthorized data.',
        'url': '/challenge/idor',
        'objectives': [
            'Access other users\' profiles by changing the ID',
            'Find private user data',
            'Download restricted files',
            'Find the hidden admin flag'
        ],
        'hints': [
            'Profile IDs are sequential integers',
            'Try accessing profiles 1 through 10',
            'The API endpoint might reveal more data than the UI'
        ],
        'flags': 2,
        'icon': '🆔'
    },
    {
        'id': 'crypto',
        'name': 'Crypto Challenges',
        'difficulty': 'Hard',
        'difficulty_color': '#dc3545',
        'category': 'Crypto',
        'description': 'Break weak cryptographic implementations to reveal hidden flags.',
        'url': '/challenge/crypto',
        'objectives': [
            'Decode the Base64 encoded secret',
            'Break the Caesar cipher',
            'Crack the weak hash',
            'Exploit the ECB mode weakness'
        ],
        'hints': [
            'Not all encoding is encryption',
            'ROT13 is a classic Caesar cipher variant',
            'MD5 hashes can be reversed with rainbow tables',
            'ECB mode encrypts identical blocks identically'
        ],
        'flags': 3,
        'icon': '🔑'
    },
]


# ============================================================
# MAIN ROUTES
# ============================================================

@app.route('/')
def index():
    return render_template('index.html', challenges=CHALLENGES)

@app.route('/scoreboard')
def scoreboard():
    flags_found = session.get('flags', {})
    total_flags = sum(c['flags'] for c in CHALLENGES)
    found_count = len(flags_found)
    return render_template('scoreboard.html',
                           challenges=CHALLENGES,
                           flags_found=flags_found,
                           total_flags=total_flags,
                           found_count=found_count)

@app.route('/submit-flag', methods=['POST'])
def submit_flag():
    flag = request.form.get('flag', '').strip()
    all_flags = {
        'FLAG{sql_1nj3ct10n_m4st3r_2024}': ('sqli', 'Login Bypass Flag'),
        'FLAG{bl1nd_sql1_pr0_h4ck3r}': ('sqli', 'Blind SQLi Flag'),
        'FLAG{un10n_s3l3ct_ftw}': ('sqli', 'Union Select Flag'),
        'FLAG{y0u_dump3d_th3_t4bl3}': ('sqli', 'Table Dump Flag'),
        'FLAG{r3fl3ct3d_xss_f0und}': ('xss', 'Reflected XSS Flag'),
        'FLAG{st0r3d_xss_p3rs1st3nt}': ('xss', 'Stored XSS Flag'),
        'FLAG{c0mm4nd_1nj3ct10n_r00t}': ('cmdi', 'Command Injection Flag'),
        'FLAG{p1p3_ch41n_m4st3r}': ('cmdi', 'Pipe Chain Flag'),
        'FLAG{br0k3n_4uth_byp4ss3d}': ('auth', 'Auth Bypass Flag'),
        'FLAG{jwt_n0n3_4lg0r1thm}': ('auth', 'JWT None Algorithm Flag'),
        'FLAG{p4th_tr4v3rs4l_t0_r00t}': ('traversal', 'Path Traversal Flag'),
        'FLAG{d1r3ct0ry_tr4v3rs4l_w1n}': ('traversal', 'Directory Traversal Flag'),
        'FLAG{s3ns1t1v3_f1l3_3xp0s3d}': ('traversal', 'Sensitive File Flag'),
        'FLAG{1d0r_4cc3ss_c0ntr0l_f41l}': ('idor', 'IDOR Access Flag'),
        'FLAG{3num3r4t10n_1s_k3y}': ('idor', 'Enumeration Flag'),
        'FLAG{b4s364_1s_n0t_3ncrypt10n}': ('crypto', 'Base64 Flag'),
        'FLAG{c43s4r_c1ph3r_cr4ck3d}': ('crypto', 'Caesar Cipher Flag'),
        'FLAG{md5_r41nb0w_t4bl3}': ('crypto', 'MD5 Crack Flag'),
    }

    if flag in all_flags:
        challenge_id, flag_name = all_flags[flag]
        if 'flags' not in session:
            session['flags'] = {}
        session['flags'][flag] = {'challenge': challenge_id, 'name': flag_name, 'time': time.time()}
        session.modified = True
        return jsonify({'success': True, 'message': f'Correct! {flag_name} captured!', 'challenge': challenge_id})
    return jsonify({'success': False, 'message': 'Invalid flag. Keep trying!'})


# ============================================================
# CHALLENGE 1: SQL INJECTION
# ============================================================

@app.route('/challenge/sqli')
def sqli_index():
    return render_template('challenges/sqli.html')

@app.route('/challenge/sqli/login', methods=['GET', 'POST'])
def sqli_login():
    error = None
    result = None
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        conn = get_mysql_connection()
        if conn:
            cursor = conn.cursor(dictionary=True)
            # INTENTIONALLY VULNERABLE - string concatenation in SQL
            query = f"SELECT * FROM users WHERE username='{username}' AND password='{password}'"
            try:
                cursor.execute(query)
                result = cursor.fetchall()
                if not result:
                    error = "Invalid credentials"
            except Exception as e:
                error = f"SQL Error: {e}"
            finally:
                cursor.close()
                conn.close()
        else:
            error = "Database connection failed. Make sure MySQL container is running."
    return render_template('challenges/sqli_login.html', error=error, result=result)

@app.route('/challenge/sqli/search')
def sqli_search():
    query = request.args.get('q', '')
    results = []
    error = None
    if query:
        conn = get_mysql_connection()
        if conn:
            cursor = conn.cursor(dictionary=True)
            # INTENTIONALLY VULNERABLE - string concatenation
            sql = f"SELECT id, name, description, price, category FROM products WHERE name LIKE '%{query}%' OR description LIKE '%{query}%'"
            try:
                cursor.execute(sql)
                results = cursor.fetchall()
            except Exception as e:
                error = f"SQL Error: {e}"
            finally:
                cursor.close()
                conn.close()
    return render_template('challenges/sqli_search.html', query=query, results=results, error=error)


# ============================================================
# CHALLENGE 2: XSS
# ============================================================

# In-memory guestbook for stored XSS
guestbook_entries = [
    {'name': 'Admin', 'message': 'Welcome to the guestbook! Feel free to leave a message.', 'time': '2024-01-01 12:00'},
    {'name': 'John', 'message': 'Great platform for learning!', 'time': '2024-01-02 14:30'},
]

@app.route('/challenge/xss')
def xss_index():
    return render_template('challenges/xss.html')

@app.route('/challenge/xss/search')
def xss_search():
    query = request.args.get('q', '')
    # INTENTIONALLY VULNERABLE - reflected XSS, output not escaped
    results = []
    if query:
        results = [
            {'title': 'Security Guide', 'desc': 'Learn about web security'},
            {'title': 'XSS Prevention', 'desc': 'How to prevent cross-site scripting'},
        ]
    return render_template('challenges/xss_search.html', query=query, results=results)

@app.route('/challenge/xss/guestbook', methods=['GET', 'POST'])
def xss_guestbook():
    if request.method == 'POST':
        name = request.form.get('name', 'Anonymous')
        message = request.form.get('message', '')
        # INTENTIONALLY VULNERABLE - no sanitization
        guestbook_entries.append({
            'name': name,
            'message': message,
            'time': time.strftime('%Y-%m-%d %H:%M')
        })
    return render_template('challenges/xss_guestbook.html', entries=guestbook_entries)

@app.route('/challenge/xss/filtered')
def xss_filtered():
    query = request.args.get('q', '')
    # INTENTIONALLY VULNERABLE - weak filter that can be bypassed
    filtered = query.replace('<script>', '').replace('</script>', '')
    return render_template('challenges/xss_filtered.html', query=filtered)

@app.route('/challenge/xss/cookie')
def xss_cookie():
    resp = make_response(render_template('challenges/xss_cookie.html'))
    resp.set_cookie('admin_session', 'FLAG{r3fl3ct3d_xss_f0und}', httponly=False)
    return resp


# ============================================================
# CHALLENGE 3: COMMAND INJECTION
# ============================================================

@app.route('/challenge/cmdi')
def cmdi_index():
    return render_template('challenges/cmdi.html')

@app.route('/challenge/cmdi/ping', methods=['GET', 'POST'])
def cmdi_ping():
    output = ''
    host = ''
    if request.method == 'POST':
        host = request.form.get('host', '')
        # INTENTIONALLY VULNERABLE - direct command injection
        try:
            result = subprocess.run(
                f'ping -c 2 {host}',
                shell=True,
                capture_output=True,
                text=True,
                timeout=10
            )
            output = result.stdout + result.stderr
        except subprocess.TimeoutExpired:
            output = "Command timed out"
        except Exception as e:
            output = f"Error: {e}"
    return render_template('challenges/cmdi_ping.html', output=output, host=host)

@app.route('/challenge/cmdi/dns', methods=['GET', 'POST'])
def cmdi_dns():
    output = ''
    domain = ''
    if request.method == 'POST':
        domain = request.form.get('domain', '')
        # INTENTIONALLY VULNERABLE - command injection with basic filter
        # Filters semicolons but not pipes or &&
        filtered_domain = domain.replace(';', '')
        try:
            result = subprocess.run(
                f'nslookup {filtered_domain}',
                shell=True,
                capture_output=True,
                text=True,
                timeout=10
            )
            output = result.stdout + result.stderr
        except subprocess.TimeoutExpired:
            output = "Command timed out"
        except Exception as e:
            output = f"Error: {e}"
    return render_template('challenges/cmdi_dns.html', output=output, domain=domain)


# ============================================================
# CHALLENGE 4: BROKEN AUTHENTICATION
# ============================================================

@app.route('/challenge/auth')
def auth_index():
    return render_template('challenges/auth.html')

@app.route('/challenge/auth/login', methods=['GET', 'POST'])
def auth_login():
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        conn = get_sqlite_connection('auth.db')
        c = conn.cursor()
        pw_hash = hashlib.md5(password.encode()).hexdigest()
        c.execute('SELECT * FROM auth_users WHERE username=? AND password_hash=?', (username, pw_hash))
        user = c.fetchone()
        conn.close()
        if user:
            # Create JWT token
            token = jwt.encode({
                'user_id': user['id'],
                'username': user['username'],
                'role': user['role'],
                'exp': time.time() + 3600
            }, JWT_SECRET, algorithm='HS256')
            resp = make_response(redirect(url_for('auth_dashboard')))
            resp.set_cookie('auth_token', token)
            return resp
        error = "Invalid credentials"
    return render_template('challenges/auth_login.html', error=error)

@app.route('/challenge/auth/dashboard')
def auth_dashboard():
    token = request.cookies.get('auth_token')
    if not token:
        return redirect(url_for('auth_login'))
    try:
        # INTENTIONALLY VULNERABLE - accepts 'none' algorithm
        header = jwt.get_unverified_header(token)
        if header.get('alg') == 'none':
            payload = jwt.decode(token, options={"verify_signature": False}, algorithms=["none"])
        else:
            payload = jwt.decode(token, JWT_SECRET, algorithms=['HS256'])

        is_admin = payload.get('role') == 'admin'
        flag = None
        if is_admin:
            flag = 'FLAG{jwt_n0n3_4lg0r1thm}'
        return render_template('challenges/auth_dashboard.html',
                               user=payload, is_admin=is_admin, flag=flag)
    except jwt.ExpiredSignatureError:
        return redirect(url_for('auth_login'))
    except Exception as e:
        return render_template('challenges/auth_dashboard.html', error=str(e))

@app.route('/challenge/auth/reset', methods=['GET', 'POST'])
def auth_reset():
    message = None
    if request.method == 'POST':
        username = request.form.get('username', '')
        # INTENTIONALLY VULNERABLE - predictable reset token
        reset_token = hashlib.md5(f"{username}:reset:2024".encode()).hexdigest()
        message = f"Password reset link sent! (Debug: /challenge/auth/reset-confirm?token={reset_token}&user={username})"
    return render_template('challenges/auth_reset.html', message=message)

@app.route('/challenge/auth/reset-confirm')
def auth_reset_confirm():
    token = request.args.get('token', '')
    username = request.args.get('user', '')
    expected = hashlib.md5(f"{username}:reset:2024".encode()).hexdigest()
    if token == expected:
        return render_template('challenges/auth_reset_confirm.html',
                               success=True, username=username)
    return render_template('challenges/auth_reset_confirm.html', success=False)


# ============================================================
# CHALLENGE 5: PATH TRAVERSAL
# ============================================================

@app.route('/challenge/traversal')
def traversal_index():
    return render_template('challenges/traversal.html')

@app.route('/challenge/traversal/read')
def traversal_read():
    filename = request.args.get('file', 'readme.txt')
    # INTENTIONALLY VULNERABLE - no path validation
    base_path = os.path.join(os.path.dirname(__file__), 'public_files')
    os.makedirs(base_path, exist_ok=True)

    # Create some public files if they don't exist
    readme_path = os.path.join(base_path, 'readme.txt')
    if not os.path.exists(readme_path):
        with open(readme_path, 'w') as f:
            f.write("Welcome to the file viewer!\nOnly public files should be accessible here.\n")
        with open(os.path.join(base_path, 'info.txt'), 'w') as f:
            f.write("Server Info:\nOS: Linux\nWeb Server: Nginx + Flask\n")

    filepath = os.path.join(base_path, filename)
    try:
        with open(filepath, 'r') as f:
            content = f.read()
    except FileNotFoundError:
        content = f"File not found: {filename}"
    except Exception as e:
        content = f"Error reading file: {e}"
    return render_template('challenges/traversal_read.html',
                           filename=filename, content=content)

@app.route('/challenge/traversal/download')
def traversal_download():
    filename = request.args.get('file', '')
    if not filename:
        abort(400)
    # INTENTIONALLY VULNERABLE - basic filter that can be bypassed
    if '../' in filename:
        # First level filter - can be bypassed with ..%2f or ....//
        filename = filename.replace('../', '')
    base_path = os.path.join(os.path.dirname(__file__), 'public_files')
    filepath = os.path.join(base_path, filename)
    try:
        return send_file(filepath, as_attachment=True)
    except Exception:
        abort(404)


# ============================================================
# CHALLENGE 6: IDOR
# ============================================================

@app.route('/challenge/idor')
def idor_index():
    return render_template('challenges/idor.html')

@app.route('/challenge/idor/profile/<int:user_id>')
def idor_profile(user_id):
    # INTENTIONALLY VULNERABLE - no authorization check
    conn = get_sqlite_connection('idor.db')
    c = conn.cursor()
    c.execute('SELECT * FROM profiles WHERE id=?', (user_id,))
    profile = c.fetchone()
    conn.close()
    if profile:
        return render_template('challenges/idor_profile.html', profile=dict(profile))
    abort(404)

@app.route('/api/user/<int:user_id>')
def idor_api(user_id):
    # INTENTIONALLY VULNERABLE - API exposes all data including secrets
    conn = get_sqlite_connection('idor.db')
    c = conn.cursor()
    c.execute('SELECT * FROM profiles WHERE id=?', (user_id,))
    profile = c.fetchone()
    conn.close()
    if profile:
        return jsonify(dict(profile))
    return jsonify({'error': 'User not found'}), 404


# ============================================================
# CHALLENGE 7: CRYPTO
# ============================================================

@app.route('/challenge/crypto')
def crypto_index():
    return render_template('challenges/crypto.html')

@app.route('/challenge/crypto/base64')
def crypto_base64():
    # Base64 "encrypted" secret
    encoded = base64.b64encode(b'FLAG{b4s364_1s_n0t_3ncrypt10n}').decode()
    return render_template('challenges/crypto_base64.html', encoded=encoded)

@app.route('/challenge/crypto/caesar')
def crypto_caesar():
    # ROT13 encoded flag
    flag = 'FLAG{c43s4r_c1ph3r_cr4ck3d}'
    rot13 = flag.translate(str.maketrans(
        'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz',
        'NOPQRSTUVWXYZABCDEFGHIJKLMnopqrstuvwxyzabcdefghijklm'
    ))
    return render_template('challenges/crypto_caesar.html', encrypted=rot13)

@app.route('/challenge/crypto/hash')
def crypto_hash():
    # Weak MD5 hash cracking
    flag = 'FLAG{md5_r41nb0w_t4bl3}'
    hashed = hashlib.md5(flag.encode()).hexdigest()
    # Also provide some easier hashes to crack
    hashes = [
        {'hash': hashlib.md5(b'password').hexdigest(), 'hint': 'A very common password'},
        {'hash': hashlib.md5(b'admin').hexdigest(), 'hint': 'Default admin credential'},
        {'hash': hashed, 'hint': 'The flag itself is the plaintext'},
    ]
    return render_template('challenges/crypto_hash.html', hashes=hashes)

@app.route('/challenge/crypto/verify', methods=['POST'])
def crypto_verify():
    answer = request.form.get('answer', '')
    challenge = request.form.get('challenge', '')
    solutions = {
        'base64': 'FLAG{b4s364_1s_n0t_3ncrypt10n}',
        'caesar': 'FLAG{c43s4r_c1ph3r_cr4ck3d}',
        'hash': 'FLAG{md5_r41nb0w_t4bl3}',
    }
    if challenge in solutions and answer == solutions[challenge]:
        return jsonify({'success': True, 'message': f'Correct! Flag: {answer}'})
    return jsonify({'success': False, 'message': 'Incorrect. Try again!'})


# ============================================================
# ERROR HANDLERS
# ============================================================

@app.errorhandler(404)
def not_found(e):
    return render_template('error.html', code=404, message="Page not found"), 404

@app.errorhandler(500)
def server_error(e):
    return render_template('error.html', code=500, message="Internal server error"), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
