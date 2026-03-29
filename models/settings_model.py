from .db import get_db_connection

class SettingsModel:
    @staticmethod
    async def get_all_settings():
        async with get_db_connection() as db:
            cursor = await db.execute("SELECT key, value FROM settings")
            settings = await cursor.fetchall()
        return {s['key']: s['value'] for s in settings}

    @staticmethod
    async def get_setting(key):
        async with get_db_connection() as db:
            cursor = await db.execute("SELECT value FROM settings WHERE key=?", (key,))
            row = await cursor.fetchone()
        return row['value'] if row else None

    @staticmethod
    async def update_setting(key, value):
        async with get_db_connection() as db:
            await db.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
            await db.commit()
