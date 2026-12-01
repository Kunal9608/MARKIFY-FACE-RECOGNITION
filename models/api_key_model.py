import re
import secrets
from datetime import datetime
from .db import get_db_connection
from utils.crypto import generate_api_key, hash_api_key


def _slugify_tenant(client_name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", client_name.lower()).strip("-")[:24] or "client"
    return f"{slug}-{secrets.token_hex(3)}"


class ApiKeyModel:
    @staticmethod
    async def ensure_schema():
        async with get_db_connection() as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS api_keys (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    client_name TEXT NOT NULL,
                    tenant_id TEXT UNIQUE NOT NULL,
                    key_prefix TEXT NOT NULL,
                    key_hash TEXT UNIQUE NOT NULL,
                    scopes TEXT NOT NULL DEFAULT 'mark,attendance:read,staff:read,staff:write,reports:read',
                    office_time TEXT NOT NULL DEFAULT '09:00',
                    server_status TEXT NOT NULL DEFAULT 'online',
                    is_active INTEGER NOT NULL DEFAULT 1,
                    last_used_at TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            await db.commit()

    @staticmethod
    async def create_client(client_name: str, scopes: list[str] | None = None, office_time: str = "09:00"):
        await ApiKeyModel.ensure_schema()
        tenant_id = _slugify_tenant(client_name)
        raw_key, key_prefix, key_hash = generate_api_key()
        scope_str = ",".join(scopes) if scopes else "mark,attendance:read,staff:read,staff:write,reports:read"

        async with get_db_connection() as db:
            cur = await db.execute(
                """
                INSERT INTO api_keys (client_name, tenant_id, key_prefix, key_hash, scopes, office_time, server_status, is_active)
                VALUES (?, ?, ?, ?, ?, ?, 'online', 1)
                """,
                (client_name.strip(), tenant_id, key_prefix, key_hash, scope_str, office_time),
            )
            await db.commit()
            key_id = cur.lastrowid

        return {
            "id": key_id,
            "client_name": client_name.strip(),
            "tenant_id": tenant_id,
            "key_prefix": key_prefix,
            "api_key": raw_key,  # Returned once on creation
            "scopes": scope_str.split(","),
            "office_time": office_time,
            "server_status": "online",
            "is_active": True,
        }

    @staticmethod
    async def verify_key(raw_key: str):
        if not raw_key or not raw_key.startswith("mk_live_"):
            return None
        key_hash = hash_api_key(raw_key)
        await ApiKeyModel.ensure_schema()
        async with get_db_connection() as db:
            cursor = await db.execute(
                "SELECT * FROM api_keys WHERE key_hash = ? AND is_active = 1",
                (key_hash,),
            )
            row = await cursor.fetchone()
            if not row:
                return None
            await db.execute(
                "UPDATE api_keys SET last_used_at = ? WHERE id = ?",
                (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), row["id"]),
            )
            await db.commit()
        d = dict(row)
        d["scopes"] = [s.strip() for s in (d.get("scopes") or "").split(",") if s.strip()]
        return d

    @staticmethod
    async def list_clients():
        await ApiKeyModel.ensure_schema()
        today = datetime.now().strftime("%Y-%m-%d")
        async with get_db_connection() as db:
            cursor = await db.execute(
                """
                SELECT k.id, k.client_name, k.tenant_id, k.key_prefix, k.scopes,
                       k.office_time, k.server_status, k.is_active, k.last_used_at, k.created_at,
                       (SELECT COUNT(id) FROM staff s WHERE s.tenant_id = k.tenant_id) AS staff_count,
                       (SELECT COUNT(id) FROM attendance a WHERE a.tenant_id = k.tenant_id AND a.date = ?) AS today_present
                FROM api_keys k
                ORDER BY k.id DESC
                """,
                (today,),
            )
            rows = await cursor.fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["scopes"] = [s.strip() for s in (d.get("scopes") or "").split(",") if s.strip()]
            d["is_active"] = bool(d["is_active"])
            if d.get("created_at") and hasattr(d["created_at"], "isoformat"):
                d["created_at"] = d["created_at"].isoformat()
            out.append(d)
        return out

    @staticmethod
    async def update_client(key_id: int, is_active=None, server_status=None, office_time=None):
        fields = []
        params = []
        if is_active is not None:
            fields.append("is_active = ?")
            params.append(1 if is_active else 0)
        if server_status in ("online", "offline"):
            fields.append("server_status = ?")
            params.append(server_status)
        if office_time and re.match(r"^([01]\d|2[0-3]):[0-5]\d$", office_time):
            fields.append("office_time = ?")
            params.append(office_time)
        if not fields:
            return False
        params.append(key_id)
        async with get_db_connection() as db:
            await db.execute(f"UPDATE api_keys SET {', '.join(fields)} WHERE id = ?", params)
            await db.commit()
        return True

    @staticmethod
    async def rotate_key(key_id: int):
        raw_key, key_prefix, key_hash = generate_api_key()
        async with get_db_connection() as db:
            cursor = await db.execute("SELECT client_name, tenant_id FROM api_keys WHERE id = ?", (key_id,))
            row = await cursor.fetchone()
            if not row:
                return None
            await db.execute(
                "UPDATE api_keys SET key_prefix = ?, key_hash = ?, is_active = 1 WHERE id = ?",
                (key_prefix, key_hash, key_id),
            )
            await db.commit()
        return {
            "id": key_id,
            "client_name": row["client_name"],
            "tenant_id": row["tenant_id"],
            "key_prefix": key_prefix,
            "api_key": raw_key,
        }

    @staticmethod
    async def delete_client(key_id: int):
        async with get_db_connection() as db:
            cursor = await db.execute("SELECT tenant_id FROM api_keys WHERE id = ?", (key_id,))
            row = await cursor.fetchone()
            if not row:
                return False
            tenant_id = row["tenant_id"]
            await db.execute("DELETE FROM attendance WHERE tenant_id = ?", (tenant_id,))
            await db.execute("DELETE FROM staff WHERE tenant_id = ?", (tenant_id,))
            await db.execute("DELETE FROM api_keys WHERE id = ?", (key_id,))
            await db.commit()
        return True
