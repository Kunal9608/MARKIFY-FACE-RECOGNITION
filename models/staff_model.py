from .db import get_db_connection

class StaffModel:
    @staticmethod
    async def get_all_staff():
        async with get_db_connection() as db:
            cursor = await db.execute("SELECT id, name, employee_code, dob, role, salary, aadhaar, contact, email, created_at FROM staff")
            staff = await cursor.fetchall()
            
        result = []
        for s in staff:
            d = dict(s)
            if d.get('created_at') and hasattr(d['created_at'], 'isoformat'):
                d['created_at'] = d['created_at'].isoformat()
            result.append(d)
        return result

    @staticmethod
    async def get_staff_with_encodings():
        async with get_db_connection() as db:
            cursor = await db.execute("SELECT id, name, employee_code, face_encoding FROM staff WHERE face_encoding IS NOT NULL")
            staff = await cursor.fetchall()
        return [dict(s) for s in staff]

    @staticmethod
    async def get_staff_by_id(staff_id):
        async with get_db_connection() as db:
            cursor = await db.execute("SELECT * FROM staff WHERE id=?", (staff_id,))
            staff = await cursor.fetchone()
        
        if not staff:
            return None
        d = dict(staff)
        if d.get('created_at') and hasattr(d['created_at'], 'isoformat'):
            d['created_at'] = d['created_at'].isoformat()
        return d

    @staticmethod
    async def get_staff_by_code(employee_code):
        async with get_db_connection() as db:
            cursor = await db.execute("SELECT * FROM staff WHERE employee_code=?", (employee_code,))
            staff = await cursor.fetchone()
        
        if not staff:
            return None
        d = dict(staff)
        if d.get('created_at') and hasattr(d['created_at'], 'isoformat'):
            d['created_at'] = d['created_at'].isoformat()
        return d

    @staticmethod
    async def check_duplicate_details(contact, aadhaar, email, exclude_id=None):
        async with get_db_connection() as db:
            query = "SELECT contact, aadhaar, email FROM staff WHERE (contact=? OR aadhaar=? OR email=?)"
            params = [contact, aadhaar, email]
            
            if exclude_id:
                query += " AND id != ?"
                params.append(exclude_id)
                
            cursor = await db.execute(query, params)
            duplicates = await cursor.fetchall()
        return [dict(d) for d in duplicates]

    @staticmethod
    async def add_staff(data, encoding_blob):
        async with get_db_connection() as db:
            cur = await db.execute('''
                INSERT INTO staff (name, employee_code, dob, role, salary, aadhaar, contact, email, face_encoding)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (data['name'], data['employee_code'], data['dob'], data['role'], 
                  data.get('salary', 0), data['aadhaar'], data['contact'], data.get('email', ''), encoding_blob))
            await db.commit()
            return cur.lastrowid

    @staticmethod
    async def update_staff(staff_id, data, encoding_blob=None):
        async with get_db_connection() as db:
            if encoding_blob:
                await db.execute('''
                    UPDATE staff SET name=?, dob=?, role=?, salary=?, aadhaar=?, contact=?, email=?, face_encoding=?
                    WHERE id=?
                ''', (data['name'], data['dob'], data['role'], data.get('salary', 0), 
                      data['aadhaar'], data['contact'], data.get('email', ''), encoding_blob, staff_id))
            else:
                await db.execute('''
                    UPDATE staff SET name=?, dob=?, role=?, salary=?, aadhaar=?, contact=?, email=?
                    WHERE id=?
                ''', (data['name'], data['dob'], data['role'], data.get('salary', 0), 
                      data['aadhaar'], data['contact'], data.get('email', ''), staff_id))
            await db.commit()
            return True

    @staticmethod
    async def delete_staff(staff_id):
        async with get_db_connection() as db:
            await db.execute("DELETE FROM staff WHERE id=?", (staff_id,))
            await db.execute("DELETE FROM attendance WHERE staff_id=?", (staff_id,))
            await db.commit()
        return True
