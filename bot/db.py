import psycopg2
from psycopg2.extras import RealDictCursor
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5433/bot_posts")

def get_conn():
    return psycopg2.connect(DATABASE_URL)

def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS posts (
            id SERIAL PRIMARY KEY,
            title TEXT,
            content TEXT,
            raw_response TEXT,
            created_at TIMESTAMP DEFAULT NOW()
        );
    """)
    conn.commit()
    conn.close()

def save_post(title: str, content: str, raw: str):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO posts (title, content, raw_response)
        VALUES (%s, %s, %s)
    """, (title, content, raw))
    conn.commit()
    conn.close()

def get_posts(limit=10):
    conn = get_conn()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM posts ORDER BY id DESC LIMIT %s", (limit,))
    data = cur.fetchall()
    conn.close()
    return data
