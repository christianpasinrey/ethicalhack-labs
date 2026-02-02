-- SQL Injection Challenge Database
CREATE DATABASE IF NOT EXISTS hacklab;
USE hacklab;

-- Vulnerable users table for SQL Injection challenge
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL,
    password VARCHAR(255) NOT NULL,
    email VARCHAR(100),
    role VARCHAR(20) DEFAULT 'user',
    secret_note TEXT
);

INSERT INTO users (username, password, email, role, secret_note) VALUES
('admin', 'sup3rs3cr3tp@ss!', 'admin@hacklab.local', 'admin', 'FLAG{sql_1nj3ct10n_m4st3r_2024}'),
('john', 'password123', 'john@hacklab.local', 'user', 'Nothing interesting here'),
('alice', 'alice2024', 'alice@hacklab.local', 'user', 'I like cats'),
('bob', 'qwerty', 'bob@hacklab.local', 'moderator', 'The backup server is at 10.10.10.50'),
('charlie', 'letmein', 'charlie@hacklab.local', 'user', 'My other password is hunter2');

-- Products table for blind SQL injection
CREATE TABLE IF NOT EXISTS products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    description TEXT,
    price DECIMAL(10,2),
    category VARCHAR(50),
    hidden BOOLEAN DEFAULT FALSE
);

INSERT INTO products (name, description, price, category, hidden) VALUES
('Hacking 101 Book', 'Learn the basics of ethical hacking', 29.99, 'books', FALSE),
('Pentest Toolkit', 'Professional penetration testing toolkit', 199.99, 'tools', FALSE),
('Network Scanner Pro', 'Advanced network scanning tool', 49.99, 'tools', FALSE),
('CTF Flag Collection', 'FLAG{bl1nd_sql1_pr0_h4ck3r}', 0.00, 'secret', TRUE),
('Security Course', 'Complete cybersecurity course', 99.99, 'courses', FALSE);

-- Secret credentials table
CREATE TABLE IF NOT EXISTS secret_credentials (
    id INT AUTO_INCREMENT PRIMARY KEY,
    service VARCHAR(100),
    username VARCHAR(50),
    password VARCHAR(100)
);

INSERT INTO secret_credentials (service, username, password) VALUES
('SSH Server', 'root', 'FLAG{un10n_s3l3ct_ftw}'),
('Database Backup', 'dbadmin', 'backup_pass_2024'),
('VPN Gateway', 'vpnuser', 'FLAG{y0u_dump3d_th3_t4bl3}');
