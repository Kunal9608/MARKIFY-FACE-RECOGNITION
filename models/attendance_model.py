from .db import get_db_connection
from utils.crypto import decrypt_text


def _decrypt_rows(rows):
    out = []
    for r in rows:
        d = dict(r)
        if "name" in d and d["name"] is not None:
            d["name"] = decrypt_text(d["name"])
        out.append(d)
    return out


class AttendanceModel:

    # ── Core CRUD ────────────────────────────────────────────────────────────

    @staticmethod
    async def get_all_attendance(date_filter=None, tenant_id: str = "default"):
        async with get_db_connection() as db:
            query = """
                SELECT a.id, a.tenant_id, a.date, a.time, a.status, a.late_duration, a.confidence,
                       s.name, s.employee_code
                FROM attendance a JOIN staff s ON a.staff_id = s.id
                WHERE a.tenant_id = ?
            """
            params = [tenant_id]
            if date_filter:
                query += " AND a.date = ?"
                params.append(date_filter)
            query += " ORDER BY a.date DESC, a.time DESC"
            cursor = await db.execute(query, params)
            records = await cursor.fetchall()
        return _decrypt_rows(records)

    @staticmethod
    async def get_attendance_filtered(date=None, emp_id=None, start=None, end=None, limit=None, tenant_id: str = "default"):
        async with get_db_connection() as db:
            query = """
                SELECT a.id, a.tenant_id, a.date, a.time, a.status, a.late_duration, a.confidence,
                       s.name, s.employee_code
                FROM attendance a JOIN staff s ON a.staff_id = s.id
                WHERE a.tenant_id = ?
            """
            params = [tenant_id]
            if date:
                query += " AND a.date = ?"
                params.append(date)
            if emp_id:
                query += " AND s.employee_code = ?"
                params.append(emp_id)
            if start:
                query += " AND a.date >= ?"
                params.append(start)
            if end:
                query += " AND a.date <= ?"
                params.append(end)
            query += " ORDER BY a.date DESC, a.time DESC"
            if limit:
                query += f" LIMIT {int(limit)}"

            cursor = await db.execute(query, params)
            records = await cursor.fetchall()
        return _decrypt_rows(records)

    @staticmethod
    async def get_attendance_for_staff(staff_id, start_date=None, end_date=None, tenant_id: str = "default"):
        async with get_db_connection() as db:
            query = """
                SELECT a.id, a.tenant_id, a.date, a.time, a.status, a.late_duration, a.confidence,
                       s.name, s.employee_code
                FROM attendance a JOIN staff s ON a.staff_id = s.id
                WHERE a.staff_id = ? AND a.tenant_id = ?
            """
            params = [staff_id, tenant_id]
            if start_date and end_date:
                query += " AND a.date BETWEEN ? AND ?"
                params.extend([start_date, end_date])
            query += " ORDER BY a.date DESC, a.time DESC"
            cursor = await db.execute(query, params)
            records = await cursor.fetchall()
        return _decrypt_rows(records)

    @staticmethod
    async def check_marked_today(staff_id, date_str, tenant_id: str = "default"):
        async with get_db_connection() as db:
            cursor = await db.execute(
                "SELECT id FROM attendance WHERE staff_id=? AND date=? AND tenant_id=?",
                (staff_id, date_str, tenant_id),
            )
            record = await cursor.fetchone()
        return record is not None

    @staticmethod
    async def mark_attendance(staff_id, date_str, time_str, status, late_duration, confidence, tenant_id: str = "default"):
        async with get_db_connection() as db:
            await db.execute(
                """
                INSERT INTO attendance (tenant_id, staff_id, date, time, status, late_duration, confidence)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (tenant_id, staff_id, date_str, time_str, status, late_duration, confidence),
            )
            await db.commit()

    # ── Dashboard ────────────────────────────────────────────────────────────

    @staticmethod
    async def get_daily_stats(date_str, tenant_id: str = "default"):
        async with get_db_connection() as db:
            cursor = await db.execute("SELECT COUNT(id) as count FROM staff WHERE tenant_id=?", (tenant_id,))
            total_staff_row = await cursor.fetchone()
            total_staff = total_staff_row["count"]

            cursor = await db.execute(
                "SELECT COUNT(id) as count FROM attendance WHERE date=? AND tenant_id=?",
                (date_str, tenant_id),
            )
            present_row = await cursor.fetchone()
            present = present_row["count"]

            cursor = await db.execute(
                "SELECT COUNT(id) as count FROM attendance WHERE date=? AND status='Late' AND tenant_id=?",
                (date_str, tenant_id),
            )
            late_row = await cursor.fetchone()
            late = late_row["count"]

        return {"total_staff": total_staff, "present": present, "late": late, "absent": max(0, total_staff - present)}

    @staticmethod
    async def clear_attendance(date_str, tenant_id: str = "default"):
        async with get_db_connection() as db:
            await db.execute("DELETE FROM attendance WHERE date=? AND tenant_id=?", (date_str, tenant_id))
            await db.commit()

    @staticmethod
    async def get_7_day_trend(tenant_id: str = "default"):
        async with get_db_connection() as db:
            query = """
                SELECT date,
                       COUNT(id) as present_count,
                       SUM(CASE WHEN status = 'Late' THEN 1 ELSE 0 END) as late_count
                FROM attendance
                WHERE tenant_id = ? AND date >= date('now', '-6 days')
                GROUP BY date ORDER BY date ASC
            """
            cursor = await db.execute(query, (tenant_id,))
            records = await cursor.fetchall()
        return [dict(r) for r in records]

    @staticmethod
    async def get_recent_activity(limit=6, tenant_id: str = "default"):
        async with get_db_connection() as db:
            query = """
                SELECT a.date, a.time, a.status, s.name, s.employee_code
                FROM attendance a JOIN staff s ON a.staff_id = s.id
                WHERE a.tenant_id = ?
                ORDER BY a.date DESC, a.time DESC LIMIT ?
            """
            cursor = await db.execute(query, (tenant_id, limit))
            records = await cursor.fetchall()
        return _decrypt_rows(records)

    # ── Analytics ────────────────────────────────────────────────────────────

    @staticmethod
    async def get_employee_analytics(tenant_id: str = "default"):
        async with get_db_connection() as db:
            query = """
                SELECT s.name, s.employee_code,
                       COUNT(a.id)                                              AS total,
                       SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END)   AS present,
                       SUM(CASE WHEN a.status = 'Late'    THEN 1 ELSE 0 END)   AS late
                FROM staff s
                LEFT JOIN attendance a
                    ON a.staff_id = s.id
                    AND a.tenant_id = s.tenant_id
                    AND strftime('%Y-%m', a.date) = strftime('%Y-%m', 'now')
                WHERE s.tenant_id = ?
                GROUP BY s.id
                ORDER BY present DESC
            """
            cursor = await db.execute(query, (tenant_id,))
            rows = await cursor.fetchall()

        results = []
        for r in rows:
            d = dict(r)
            d["name"] = decrypt_text(d["name"])
            d["attendance_pct"] = round((d["present"] / d["total"]) * 100, 1) if d["total"] else 0
            results.append(d)
        return results

    @staticmethod
    async def get_top_late_employees(limit=5, tenant_id: str = "default"):
        async with get_db_connection() as db:
            query = """
                SELECT s.name, s.employee_code,
                       SUM(CASE WHEN a.status = 'Late' THEN 1 ELSE 0 END) AS late_count
                FROM staff s
                LEFT JOIN attendance a
                    ON a.staff_id = s.id
                    AND a.tenant_id = s.tenant_id
                    AND strftime('%Y-%m', a.date) = strftime('%Y-%m', 'now')
                WHERE s.tenant_id = ?
                GROUP BY s.id
                ORDER BY late_count DESC
                LIMIT ?
            """
            cursor = await db.execute(query, (tenant_id, limit))
            rows = await cursor.fetchall()
        return _decrypt_rows(rows)

    @staticmethod
    async def get_weekly_summary(tenant_id: str = "default"):
        async with get_db_connection() as db:
            query = """
                SELECT strftime('%Y-W%W', date) AS week,
                       COUNT(id)                                              AS total,
                       SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END)   AS present,
                       SUM(CASE WHEN status = 'Late'    THEN 1 ELSE 0 END)   AS late
                FROM attendance
                WHERE tenant_id = ? AND date >= date('now', '-56 days')
                GROUP BY week ORDER BY week ASC
            """
            cursor = await db.execute(query, (tenant_id,))
            rows = await cursor.fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    async def get_monthly_summary(tenant_id: str = "default"):
        async with get_db_connection() as db:
            query = """
                SELECT strftime('%Y-%m', date) AS month,
                       COUNT(id)                                              AS total,
                       SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END)   AS present,
                       SUM(CASE WHEN status = 'Late'    THEN 1 ELSE 0 END)   AS late
                FROM attendance
                WHERE tenant_id = ? AND date >= date('now', '-180 days')
                GROUP BY month ORDER BY month ASC
            """
            cursor = await db.execute(query, (tenant_id,))
            rows = await cursor.fetchall()
        return [dict(r) for r in rows]
