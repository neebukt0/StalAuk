import sqlite3

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

DB_PATH = eval(os.getenv("DB_PATH"))


def get_connection() -> sqlite3.Connection:
    '''Создаёт соединение SQLite с row_factory=sqlite3.Row.'''
    connection = sqlite3.connect(DB_PATH, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    '''Создаёт таблицы users и search_history и индекс при старте приложения.'''
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS search_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                query TEXT NOT NULL,
                item_id TEXT NOT NULL,
                item_name TEXT,
                icon TEXT,
                region TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_search_history_user
            ON search_history (user_id, id DESC)
            """
        )
