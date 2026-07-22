#!/usr/bin/env python
"""Setup script to create the bizora database."""

import pymysql
import os
from dotenv import load_dotenv
from urllib.parse import unquote

# Load .env
load_dotenv()

# Parse DATABASE_URL (format: mysql+pymysql://user:password@host:port/dbname)
db_url = os.getenv("DATABASE_URL")
if not db_url:
    print("ERROR: DATABASE_URL not set in .env")
    exit(1)

# Simple parser
# Expected format: mysql+pymysql://root:password@127.0.0.1:3306/bizora
try:
    parts = db_url.replace("mysql+pymysql://", "").split("@")
    user_pass = parts[0].split(":")
    user = user_pass[0]
    password = unquote(":".join(user_pass[1:]))  # URL-decode and handle : in passwords
    
    host_port = parts[1].split("/")
    host_db = host_port[0].split(":")
    host = host_db[0]
    port = int(host_db[1]) if len(host_db) > 1 else 3306
    db_name = host_port[1]
except Exception as e:
    print(f"ERROR parsing DATABASE_URL: {e}")
    exit(1)

print(f"Connecting to {host}:{port} as {user}...")

try:
    # Connect to MySQL server (no database specified yet)
    conn = pymysql.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        charset='utf8mb4'
    )
    cursor = conn.cursor()
    
    # Create database
    sql = f"CREATE DATABASE IF NOT EXISTS {db_name} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
    print(f"Running: {sql}")
    cursor.execute(sql)
    conn.commit()
    
    print(f"✓ Database '{db_name}' created successfully!")
    cursor.close()
    conn.close()
except Exception as e:
    print(f"✗ ERROR: {e}")
    exit(1)
