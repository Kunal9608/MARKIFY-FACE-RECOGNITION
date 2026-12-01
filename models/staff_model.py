from .db import get_db_connection
from utils.crypto import (
    encrypt_text,
    decrypt_text,
    encrypt_bytes,
    decrypt_bytes,
    blind_index,
)


def _decrypt_staff_row(row_dict: dict) -> dict:
    for field in ("name", "dob", "role", "aadhaar", "contact", "email"):
        if field in row_dict and row_dict[field] is not None:
            row_dict[field] = decrypt_text(row_dict[field])
    if "salary" in row_dict and row_dict["salary"] is not None:
        raw_sal = decrypt_text(row_dict["salary"])
        try:
            row_dict["salary"] = float(raw_sal) if raw_sal != "" else 0.0
        except ValueError:
            row_dict["salary"] = 0.0
    if row_dict.get("created_at") and hasattr(row_dict["created_at"], "isoformat"):
        row_dict["created_at"] = row_dict["created_at"].isoformat()
    return row_dict


class StaffModel:
    @staticmethod
    async def ensure_crypto_schema():
        async with get_db_connection() as db:
            # 1. Inspect staff schema
            cursor = await db.execute("PRAGMA table_info(staff)")
            cols = {row["name"] for row in await cursor.fetchall()}
            for col in ("contact_hash", "aadhaar_hash", "email_hash"):
                if col not in cols:
                    await db.execute(f"ALTER TABLE staff ADD COLUMN {col} TEXT")
            if "tenant_id" not in cols:
                await db.execute("ALTER TABLE staff ADD COLUMN tenant_id TEXT NOT NULL DEFAULT 'default'")

            # Check if old single-column UNIQUE on employee_code needs upgrade to UNIQUE(tenant_id, employee_code)
            ddl_cur = await db.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='staff'")
            ddl_row = await ddl_cur.fetchone()
            ddl = ddl_row["sql"] if ddl_row and ddl_row["sql"] else ""
            if "UNIQUE(tenant_id, employee_code)" not in ddl and "UNIQUE (tenant_id, employee_code)" not in ddl:
                await db.execute("PRAGMA foreign_keys=OFF")
                await db.execute(
                    """
                    CREATE TABLE IF NOT EXISTS staff_v2 (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        tenant_id TEXT NOT NULL DEFAULT 'default',
                        name TEXT NOT NULL,
                        employee_code TEXT NOT NULL,
                        dob TEXT NOT NULL,
                        role TEXT,
                        salary TEXT,
                        aadhaar TEXT,
                        contact TEXT,
                        email TEXT,
                        face_encoding BLOB,
                        contact_hash TEXT,
                        aadhaar_hash TEXT,
                        email_hash TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(tenant_id, employee_code)
                    )
                    """
                )
                await db.execute(
                    """
                    INSERT INTO staff_v2 (
                        id, tenant_id, name, employee_code, dob, role, salary,
                        aadhaar, contact, email, face_encoding,
                        contact_hash, aadhaar_hash, email_hash, created_at
                    )
                    SELECT
                        id, COALESCE(NULLIF(tenant_id, ''), 'default'), name, employee_code, dob, role, salary,
                        aadhaar, contact, email, face_encoding,
                        contact_hash, aadhaar_hash, email_hash, created_at
                    FROM staff
                    """
                )
                await db.execute("DROP TABLE staff")
                await db.execute("ALTER TABLE staff_v2 RENAME TO staff")
                await db.execute("PRAGMA foreign_keys=ON")

            await db.execute("CREATE INDEX IF NOT EXISTS idx_staff_tenant ON staff(tenant_id)")

            # 2. Ensure attendance has tenant_id
            att_cur = await db.execute("PRAGMA table_info(attendance)")
            att_cols = {row["name"] for row in await att_cur.fetchall()}
            if "tenant_id" not in att_cols:
                await db.execute("ALTER TABLE attendance ADD COLUMN tenant_id TEXT NOT NULL DEFAULT 'default'")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_att_tenant_date ON attendance(tenant_id, date)")

            await db.commit()

        from .api_key_model import ApiKeyModel
        await ApiKeyModel.ensure_schema()

    @staticmethod
    async def migrate_plaintext_records():
        await StaffModel.ensure_crypto_schema()
        async with get_db_connection() as db:
            cursor = await db.execute("SELECT * FROM staff")
            rows = await cursor.fetchall()
            for r in rows:
                d = dict(r)
                needs_update = False
                for f in ("name", "dob", "role", "salary", "aadhaar", "contact", "email"):
                    val = d.get(f)
                    if val is not None and str(val) != "" and not str(val).startswith("ENCv1:"):
                        needs_update = True
                        break
                enc_blob = d.get("face_encoding")
                if enc_blob and not bytes(enc_blob).startswith(b"ENCB1:"):
                    needs_update = True
                if not d.get("contact_hash") or not d.get("aadhaar_hash"):
                    needs_update = True

                if needs_update:
                    plain_name = decrypt_text(d.get("name"))
                    plain_dob = decrypt_text(d.get("dob"))
                    plain_role = decrypt_text(d.get("role"))
                    plain_sal = decrypt_text(d.get("salary"))
                    plain_aadhaar = decrypt_text(d.get("aadhaar"))
                    plain_contact = decrypt_text(d.get("contact"))
                    plain_email = decrypt_text(d.get("email"))
                    new_blob = encrypt_bytes(bytes(enc_blob)) if enc_blob else None

                    await db.execute(
                        """
                        UPDATE staff
                        SET name=?, dob=?, role=?, salary=?, aadhaar=?, contact=?, email=?,
                            face_encoding=?, contact_hash=?, aadhaar_hash=?, email_hash=?
                        WHERE id=?
                        """,
                        (
                            encrypt_text(plain_name),
                            encrypt_text(plain_dob),
                            encrypt_text(plain_role),
                            encrypt_text(plain_sal),
                            encrypt_text(plain_aadhaar),
                            encrypt_text(plain_contact),
                            encrypt_text(plain_email),
                            new_blob,
                            blind_index(plain_contact),
                            blind_index(plain_aadhaar),
                            blind_index(plain_email),
                            d["id"],
                        ),
                    )
            await db.commit()

    @staticmethod
    async def get_all_staff(tenant_id: str = "default"):
        async with get_db_connection() as db:
            cursor = await db.execute(
                """
                SELECT id, tenant_id, name, employee_code, dob, role, salary, aadhaar, contact, email, created_at
                FROM staff WHERE tenant_id = ?
                """,
                (tenant_id,),
            )
            staff = await cursor.fetchall()
        return [_decrypt_staff_row(dict(s)) for s in staff]

    @staticmethod
    async def get_staff_with_encodings(tenant_id: str = "default"):
        async with get_db_connection() as db:
            cursor = await db.execute(
                """
                SELECT id, tenant_id, name, employee_code, face_encoding
                FROM staff
                WHERE tenant_id = ? AND face_encoding IS NOT NULL
                """,
                (tenant_id,),
            )
            staff = await cursor.fetchall()
        result = []
        for s in staff:
            d = dict(s)
            d["name"] = decrypt_text(d["name"])
            d["face_encoding"] = decrypt_bytes(bytes(d["face_encoding"]))
            result.append(d)
        return result

    @staticmethod
    async def get_staff_by_id(staff_id: int, tenant_id: str | None = None):
        async with get_db_connection() as db:
            if tenant_id:
                cursor = await db.execute(
                    "SELECT * FROM staff WHERE id = ? AND tenant_id = ?",
                    (staff_id, tenant_id),
                )
            else:
                cursor = await db.execute("SELECT * FROM staff WHERE id = ?", (staff_id,))
            staff = await cursor.fetchone()
        if not staff:
            return None
        d = _decrypt_staff_row(dict(staff))
        d.pop("face_encoding", None)
        return d

    @staticmethod
    async def get_staff_by_code(employee_code: str, tenant_id: str = "default"):
        async with get_db_connection() as db:
            cursor = await db.execute(
                "SELECT * FROM staff WHERE employee_code = ? AND tenant_id = ?",
                (employee_code, tenant_id),
            )
            staff = await cursor.fetchone()
        if not staff:
            return None
        d = _decrypt_staff_row(dict(staff))
        d.pop("face_encoding", None)
        return d

    @staticmethod
    async def check_duplicate_details(contact, aadhaar, email, exclude_id=None, tenant_id: str = "default"):
        c_hash = blind_index(contact) if contact else "__none__"
        a_hash = blind_index(aadhaar) if aadhaar else "__none__"
        e_hash = blind_index(email) if email else "__none__"

        async with get_db_connection() as db:
            query = """
                SELECT contact, aadhaar, email
                FROM staff
                WHERE tenant_id = ?
                  AND (contact_hash=? OR aadhaar_hash=? OR (email_hash != '' AND email_hash=?))
            """
            params = [tenant_id, c_hash, a_hash, e_hash]
            if exclude_id:
                query += " AND id != ?"
                params.append(exclude_id)
            cursor = await db.execute(query, params)
            duplicates = await cursor.fetchall()

        results = []
        for d in duplicates:
            row = dict(d)
            results.append({
                "contact": decrypt_text(row.get("contact")),
                "aadhaar": decrypt_text(row.get("aadhaar")),
                "email": decrypt_text(row.get("email")),
            })
        return results

    @staticmethod
    async def add_staff(data, encoding_blob, tenant_id: str = "default"):
        await StaffModel.ensure_crypto_schema()
        enc_blob = encrypt_bytes(encoding_blob)
        async with get_db_connection() as db:
            cur = await db.execute(
                """
                INSERT INTO staff (
                    tenant_id, name, employee_code, dob, role, salary, aadhaar, contact, email,
                    face_encoding, contact_hash, aadhaar_hash, email_hash
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    tenant_id,
                    encrypt_text(data["name"]),
                    data["employee_code"],
                    encrypt_text(data["dob"]),
                    encrypt_text(data.get("role", "")),
                    encrypt_text(data.get("salary", 0)),
                    encrypt_text(data["aadhaar"]),
                    encrypt_text(data["contact"]),
                    encrypt_text(data.get("email", "")),
                    enc_blob,
                    blind_index(data["contact"]),
                    blind_index(data["aadhaar"]),
                    blind_index(data.get("email", "")),
                ),
            )
            await db.commit()
            return cur.lastrowid

    @staticmethod
    async def update_staff(staff_id: int, data, encoding_blob=None, tenant_id: str | None = None):
        existing = await StaffModel.get_staff_by_id(staff_id, tenant_id=tenant_id)
        if not existing:
            return False

        target_tenant = tenant_id or existing.get("tenant_id", "default")
        name = data.get("name", existing["name"])
        dob = data.get("dob", existing["dob"])
        role = data.get("role", existing.get("role", ""))
        salary = data.get("salary", existing.get("salary", 0))
        aadhaar = data.get("aadhaar", existing["aadhaar"])
        contact = data.get("contact", existing["contact"])
        email = data.get("email", existing.get("email", ""))

        async with get_db_connection() as db:
            if encoding_blob:
                enc_blob = encrypt_bytes(encoding_blob)
                await db.execute(
                    """
                    UPDATE staff
                    SET name=?, dob=?, role=?, salary=?, aadhaar=?, contact=?, email=?,
                        face_encoding=?, contact_hash=?, aadhaar_hash=?, email_hash=?
                    WHERE id=? AND tenant_id=?
                    """,
                    (
                        encrypt_text(name),
                        encrypt_text(dob),
                        encrypt_text(role),
                        encrypt_text(salary),
                        encrypt_text(aadhaar),
                        encrypt_text(contact),
                        encrypt_text(email),
                        enc_blob,
                        blind_index(contact),
                        blind_index(aadhaar),
                        blind_index(email),
                        staff_id,
                        target_tenant,
                    ),
                )
            else:
                await db.execute(
                    """
                    UPDATE staff
                    SET name=?, dob=?, role=?, salary=?, aadhaar=?, contact=?, email=?,
                        contact_hash=?, aadhaar_hash=?, email_hash=?
                    WHERE id=? AND tenant_id=?
                    """,
                    (
                        encrypt_text(name),
                        encrypt_text(dob),
                        encrypt_text(role),
                        encrypt_text(salary),
                        encrypt_text(aadhaar),
                        encrypt_text(contact),
                        encrypt_text(email),
                        blind_index(contact),
                        blind_index(aadhaar),
                        blind_index(email),
                        staff_id,
                        target_tenant,
                    ),
                )
            await db.commit()
            return True

    @staticmethod
    async def delete_staff(staff_id: int, tenant_id: str | None = None):
        async with get_db_connection() as db:
            if tenant_id:
                cur = await db.execute("DELETE FROM staff WHERE id=? AND tenant_id=?", (staff_id, tenant_id))
                if cur.rowcount == 0:
                    return False
                await db.execute("DELETE FROM attendance WHERE staff_id=? AND tenant_id=?", (staff_id, tenant_id))
            else:
                await db.execute("DELETE FROM staff WHERE id=?", (staff_id,))
                await db.execute("DELETE FROM attendance WHERE staff_id=?", (staff_id,))
            await db.commit()
        return True
