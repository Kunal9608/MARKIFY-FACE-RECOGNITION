from models.staff_model import StaffModel
from face.recognition import get_face_encoding, decode_image


class StaffService:
    @staticmethod
    async def get_all_staff(tenant_id: str = "default"):
        return await StaffModel.get_all_staff(tenant_id=tenant_id)

    @staticmethod
    async def verify_details(data, tenant_id: str = "default"):
        dupes = await StaffModel.check_duplicate_details(
            data.get('contact'), data.get('aadhaar'), data.get('email', ''), tenant_id=tenant_id
        )
        if dupes:
            for d in dupes:
                if d['contact'] == data.get('contact'):
                    return False, f"Contact number {data['contact']} is already registered."
                if d['aadhaar'] == data.get('aadhaar'):
                    return False, f"Aadhaar {data['aadhaar']} is already registered."
                if d['email'] == data.get('email'):
                    return False, f"Email {data['email']} is already registered."
        return True, "Details are unique."

    @staticmethod
    async def verify_face(image_data, tenant_id: str = "default"):
        if not image_data:
            return False, "Face image capturing is required."

        frame = decode_image(image_data)
        if frame is None:
            return False, "Invalid image data."

        from face.liveness import check_liveness
        live, msg = check_liveness(frame)
        if not live:
            return False, f"Liveness Check Failed: {msg}. Please show a real face."

        try:
            encoding = get_face_encoding(frame)
        except ValueError as e:
            return False, str(e)

        if encoding is None:
            return False, "No face detected in image. Please try again."

        existing_staff = await StaffModel.get_staff_with_encodings(tenant_id=tenant_id)
        if existing_staff:
            import numpy as np
            try:
                import face_recognition
            except ImportError:
                from face import fr_engine as face_recognition
            known_encodings = [np.frombuffer(s['face_encoding'], dtype=np.float64) for s in existing_staff]
            matches = face_recognition.compare_faces(known_encodings, encoding, tolerance=0.55)

            if any(matches):
                first_match_idx = matches.index(True)
                match_staff = existing_staff[first_match_idx]
                return False, f"Face Error: {match_staff['name']} ({match_staff['employee_code']}) already registered."

        return True, "Face verified successfully."

    @staticmethod
    async def add_staff(data, tenant_id: str = "default"):
        required = ('name', 'employee_code', 'dob', 'aadhaar', 'contact')
        for field in required:
            if not str(data.get(field, '')).strip():
                return False, f"Missing required field: {field}"

        data = dict(data)
        data['name'] = str(data['name']).strip().upper()
        data['employee_code'] = str(data['employee_code']).strip().upper()
        if 'role' in data and data['role']:
            data['role'] = str(data['role']).strip().upper()

        dupes = await StaffModel.check_duplicate_details(
            data['contact'], data['aadhaar'], data.get('email', ''), tenant_id=tenant_id
        )
        if dupes:
            for d in dupes:
                if d['contact'] == data['contact']:
                    return False, f"Contact number {data['contact']} is already registered."
                if d['aadhaar'] == data['aadhaar']:
                    return False, f"Aadhaar {data['aadhaar']} is already registered."
                if data.get('email') and d['email'] == data.get('email'):
                    return False, f"Email {data['email']} is already registered."

        image_data = data.get('image')
        if not image_data:
            return False, "Face image capturing is required."

        frame = decode_image(image_data)
        if frame is None:
            return False, "Invalid image data."

        from face.liveness import check_liveness
        live, msg = check_liveness(frame)
        if not live:
            return False, f"Liveness Check Failed: {msg}. Please show a real face."

        try:
            encoding = get_face_encoding(frame)
        except ValueError as e:
            return False, str(e)

        if encoding is None:
            return False, "No face detected in image. Please try again."

        existing_staff = await StaffModel.get_staff_with_encodings(tenant_id=tenant_id)
        from face.recognition import compare_encodings
        for s in existing_staff:
            match, _ = compare_encodings(s['face_encoding'], encoding, tolerance=0.55)
            if match:
                return False, f"Face Error: {s['name']} ({s['employee_code']}) is already registered with this face."

        encoding_blob = encoding.tobytes()

        try:
            staff_id = await StaffModel.add_staff(data, encoding_blob, tenant_id=tenant_id)
            return True, f"Staff registered successfully (ID: {staff_id})."
        except Exception as e:
            if "UNIQUE" in str(e).upper():
                return False, "Employee Code already exists for this client."
            return False, "Failed to register staff."

    @staticmethod
    async def update_staff(staff_id: int, data, tenant_id: str | None = None):
        data = dict(data)
        if 'name' in data and data['name']:
            data['name'] = str(data['name']).strip().upper()
        if 'employee_code' in data and data['employee_code']:
            data['employee_code'] = str(data['employee_code']).strip().upper()
        if 'role' in data and data['role']:
            data['role'] = str(data['role']).strip().upper()

        existing = await StaffModel.get_staff_by_id(staff_id, tenant_id=tenant_id)
        if not existing:
            return False, "Staff member not found."

        target_tenant = tenant_id or existing.get('tenant_id', 'default')
        contact = data.get('contact', existing['contact'])
        aadhaar = data.get('aadhaar', existing['aadhaar'])
        email = data.get('email', existing.get('email', ''))

        dupes = await StaffModel.check_duplicate_details(
            contact, aadhaar, email, exclude_id=staff_id, tenant_id=target_tenant
        )
        if dupes:
            for d in dupes:
                if d['contact'] == contact:
                    return False, f"Contact number {contact} is already registered."
                if d['aadhaar'] == aadhaar:
                    return False, f"Aadhaar {aadhaar} is already registered."
                if email and d['email'] == email:
                    return False, f"Email {email} is already registered."

        try:
            ok = await StaffModel.update_staff(staff_id, data, tenant_id=target_tenant)
            if not ok:
                return False, "Staff member not found."
            return True, "Staff details updated successfully."
        except Exception:
            return False, "Failed to update staff details."

    @staticmethod
    async def delete_staff(staff_id: int, tenant_id: str | None = None):
        ok = await StaffModel.delete_staff(staff_id, tenant_id=tenant_id)
        if not ok:
            return False, "Staff member not found."
        return True, "Staff deleted."
