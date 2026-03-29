from .db import get_db_connection

class AdminModel:
    @staticmethod
    async def get_admin_by_username(username):
        async with get_db_connection() as db:
            cursor = await db.execute("SELECT * FROM admin WHERE username=?", (username,))
            admin = await cursor.fetchone()
        return admin

    @staticmethod
    async def update_password(admin_id, new_hashed_password):
        async with get_db_connection() as db:
            await db.execute("UPDATE admin SET password=? WHERE id=?", (new_hashed_password, admin_id))
            await db.commit()
