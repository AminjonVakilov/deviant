import os
import psycopg

DB_URL = os.getenv("DATABASE_URL")


def get_connection():
    return psycopg.connect(DB_URL)


def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS links (
                code TEXT PRIMARY KEY,
                url TEXT NOT NULL,
                clicks INTEGER DEFAULT 0
            )
        """)