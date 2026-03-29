import aiosqlite
import os
from contextlib import asynccontextmanager

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'database.db')

@asynccontextmanager
async def get_db_connection():
    """Asynchronous context manager for SQLite connections."""
    async with aiosqlite.connect(DB_PATH, timeout=30.0) as db:
        db.row_factory = aiosqlite.Row
        await db.execute('PRAGMA journal_mode=WAL;')
        yield db
