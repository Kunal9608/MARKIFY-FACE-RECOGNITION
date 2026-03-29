from .db import get_db_connection
from datetime import datetime

class AttendanceModel:

    # ── Core CRUD ────────────────────────────────────────────────────────────

    @staticmethod
    async def get_all_attendance(date_filter=None):
        async with get_db_connection() as db:
            query = '''
                SELECT a.id, a.date, a.time, a.status, a.late_duration, a.confidence,
                       s.name, s.employee_code
                FROM attendance a JOIN staff s ON a.staff_id = s.id
            '''
            params = []
            if date_filter:
                query += " WHERE a.date = ?"
                params.append(date_filter)
            query += " ORDER BY a.date DESC, a.time DESC"
            cursor = await db.execute(query, params)
            records = await cursor.fetchall()
        return [dict(r) for r in records]

    @staticmethod
    async def get_attendance_filtered(date=None, emp_id=None, start=None, end=None, limit=None):
        async with get_db_connection() as db:
            query = '''
                SELECT a.id, a.date, a.time, a.status, a.late_duration, a.confidence,
                       s.name, s.employee_code
                FROM attendance a JOIN staff s ON a.staff_id = s.id
                WHERE 1=1
            '''
            params = []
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
        return [dict(r) for r in records]

    @staticmethod
    async def get_attendance_for_staff(staff_id, start_date=None, end_date=None):
        async with get_db_connection() as db:
            query = '''
                SELECT a.id, a.date, a.time, a.status, a.late_duration, a.confidence,
                       s.name, s.employee_code
                FROM attendance a JOIN staff s ON a.staff_id = s.id
                WHERE a.staff_id = ?
            '''
            params = [staff_id]
            if start_date and end_date:
                query += " AND a.date BETWEEN ? AND ?"
                params.extend([start_date, end_date])
            query += " ORDER BY a.date DESC, a.time DESC"
            cursor = await db.execute(query, params)
            records = await cursor.fetchall()
        return [dict(r) for r in records]

    @staticmethod
    async def check_marked_today(staff_id, date_str):
        async with get_db_connection() as db:
            cursor = await db.execute(
                "SELECT id FROM attendance WHERE staff_id=? AND date=?",
                (staff_id, date_str)
            )
            record = await cursor.fetchone()
        return record is not None

    @staticmethod
    async def mark_attendance(staff_id, date_str, time_str, status, late_duration, confidence):
        async with get_db_connection() as db:
            await db.execute('''
                INSERT INTO attendance (staff_id, date, time, status, late_duration, confidence)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (staff_id, date_str, time_str, status, late_duration, confidence))
            await db.commit()

    # ── Dashboard ────────────────────────────────────────────────────────────

    @staticmethod
    async def get_daily_stats(date_str):
        async with get_db_connection() as db:
            cursor = await db.execute("SELECT COUNT(id) as count FROM staff")
            total_staff_row = await cursor.fetchone()
            total_staff = total_staff_row['count']
            
            cursor = await db.execute("SELECT COUNT(id) as count FROM attendance WHERE date=?", (date_str,))
            present_row = await cursor.fetchone()
            present = present_row['count']
            
            cursor = await db.execute("SELECT COUNT(id) as count FROM attendance WHERE date=? AND status='Late'", (date_str,))
            late_row = await cursor.fetchone()
            late = late_row['count']
            
        return {"total_staff": total_staff, "present": present, "late": late}

    @staticmethod
    async def clear_attendance(date_str):
        async with get_db_connection() as db:
            await db.execute("DELETE FROM attendance WHERE date=?", (date_str,))
            await db.commit()

    @staticmethod
    async def get_7_day_trend():
        async with get_db_connection() as db:
            query = '''
                SELECT date,
                       COUNT(id) as present_count,
                       SUM(CASE WHEN status = 'Late' THEN 1 ELSE 0 END) as late_count
                FROM attendance
                WHERE date >= date('now', '-6 days')
                GROUP BY date ORDER BY date ASC
            '''
            cursor = await db.execute(query)
            records = await cursor.fetchall()
        return [dict(r) for r in records]

    @staticmethod
    async def get_recent_activity(limit=6):
        async with get_db_connection() as db:
            query = '''
                SELECT a.date, a.time, a.status, s.name, s.employee_code
                FROM attendance a JOIN staff s ON a.staff_id = s.id
                ORDER BY a.date DESC, a.time DESC LIMIT ?
            '''
            cursor = await db.execute(query, (limit,))
            records = await cursor.fetchall()
        return [dict(r) for r in records]

    # ── Analytics ────────────────────────────────────────────────────────────

    @staticmethod
    async def get_employee_analytics():
        async with get_db_connection() as db:
            query = '''
                SELECT s.name, s.employee_code,
                       COUNT(a.id)                                              AS total,
                       SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END)   AS present,
                       SUM(CASE WHEN a.status = 'Late'    THEN 1 ELSE 0 END)   AS late
                FROM staff s
                LEFT JOIN attendance a
                    ON a.staff_id = s.id
                    AND strftime('%Y-%m', a.date) = strftime('%Y-%m', 'now')
                GROUP BY s.id
                ORDER BY present DESC
            '''
            cursor = await db.execute(query)
            rows = await cursor.fetchall()
            
        results = []
        for r in rows:
            d = dict(r)
            d['attendance_pct'] = round((d['present'] / d['total']) * 100, 1) if d['total'] else 0
            results.append(d)
        return results

    @staticmethod
    async def get_top_late_employees(limit=5):
        async with get_db_connection() as db:
            query = '''
                SELECT s.name, s.employee_code,
                       SUM(CASE WHEN a.status = 'Late' THEN 1 ELSE 0 END) AS late_count
                FROM staff s
                LEFT JOIN attendance a
                    ON a.staff_id = s.id
                    AND strftime('%Y-%m', a.date) = strftime('%Y-%m', 'now')
                GROUP BY s.id
                ORDER BY late_count DESC
                LIMIT ?
            '''
            cursor = await db.execute(query, (limit,))
            rows = await cursor.fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    async def get_weekly_summary():
        async with get_db_connection() as db:
            query = '''
                SELECT strftime('%Y-W%W', date) AS week,
                       COUNT(id)                                              AS total,
                       SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END)   AS present,
                       SUM(CASE WHEN status = 'Late'    THEN 1 ELSE 0 END)   AS late
                FROM attendance
                WHERE date >= date('now', '-56 days')
                GROUP BY week ORDER BY week ASC
            '''
            cursor = await db.execute(query)
            rows = await cursor.fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    async def get_monthly_summary():
        async with get_db_connection() as db:
            query = '''
                SELECT strftime('%Y-%m', date) AS month,
                       COUNT(id)                                              AS total,
                       SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END)   AS present,
                       SUM(CASE WHEN status = 'Late'    THEN 1 ELSE 0 END)   AS late
                FROM attendance
                WHERE date >= date('now', '-180 days')
                GROUP BY month ORDER BY month ASC
            '''
            cursor = await db.execute(query)
            rows = await cursor.fetchall()
        return [dict(r) for r in rows]
