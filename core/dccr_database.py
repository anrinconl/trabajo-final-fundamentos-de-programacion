import sqlite3
from datetime import datetime

def init_db(path="data/dccr.db"):
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.executescript("""
    CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS factors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER,
        name TEXT,
        min REAL, center REAL, max REAL, unit TEXT
    );
    """)
    conn.commit()
    return conn

def insert_project(conn, name):
    cur = conn.cursor()
    cur.execute("INSERT INTO projects (name, created_at) VALUES (?,?)",
                (name, datetime.now().isoformat()))
    conn.commit()
    return cur.lastrowid

def insert_factors(conn, project_id, factors):
    cur = conn.cursor()
    for f in factors:
        cur.execute("""INSERT INTO factors (project_id, name, min, center, max, unit)
                       VALUES (?,?,?,?,?,?)""",
                    (project_id, f["name"], f["min"], f["center"], f["max"], f.get("unit", "")))
    conn.commit()
