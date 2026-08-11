#!/usr/bin/env python
"""Create the Bizora database in PostgreSQL (idempotent).

Reads DATABASE_URL from .env, connects to the default 'postgres' database,
and creates the target database if it doesn't exist yet.
"""

import os
from urllib.parse import unquote

import psycopg2
from dotenv import load_dotenv

load_dotenv()

# Parse DATABASE_URL (format: postgresql+psycopg2://user:password@host:port/dbname)
db_url = os.getenv("DATABASE_URL")
if not db_url:
    print("ERROR: DATABASE_URL not set in .env")
    exit(1)

try:
    body = db_url.split("://", 1)[1]
    userinfo, hostinfo = body.rsplit("@", 1)
    user = userinfo.split(":", 1)[0]
    password = unquote(userinfo.split(":", 1)[1]) if ":" in userinfo else ""

    hostport, db_name = hostinfo.rsplit("/", 1)
    if ":" in hostport:
        host, port = hostport.rsplit(":", 1)
        port = int(port)
    else:
        host, port = hostport, 5432
except Exception as e:
    print(f"ERROR parsing DATABASE_URL: {e}")
    exit(1)

print(f"Connecting to {host}:{port} as {user}...")

try:
    # Connect to the always-present maintenance database
    conn = psycopg2.connect(host=host, port=port, user=user, password=password, dbname="postgres")
    conn.autocommit = True  # CREATE DATABASE cannot run inside a transaction
    cur = conn.cursor()

    cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db_name,))
    if cur.fetchone():
        print(f"✓ Database '{db_name}' already exists — nothing to do.")
    else:
        # db_name is from our own .env, safe to interpolate
        cur.execute(f'CREATE DATABASE "{db_name}"')
        print(f"✓ Database '{db_name}' created successfully!")

    cur.close()
    conn.close()
except Exception as e:
    print(f"✗ ERROR: {e}")
    exit(1)
