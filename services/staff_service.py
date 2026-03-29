from models.staff_model import StaffModel
from face.recognition import get_face_encoding, decode_image

class StaffService:
    @staticmethod
    async def get_all_staff():
        return await StaffModel.get_all_staff()

    @staticmethod
    async def verify_details(data):
        dupes = await StaffModel.check_duplicate_details(data.get('contact'), data.get('aadhaar'), data.get('email', ''))
        if dupes:
            for d in dupes:
                if d['contact'] == data.get('contact'): return False, f"Contact number {data['contact']} is already registered."
                if d['aadhaar'] == data.get('aadhaar'): return False, f"Aadhaar {data['aadhaar']} is already registered."
                if d['email'] == data.get('email'): return False, f"Email {data['email']} is already registered."
        return True, "Details are unique."
        
    @staticmethod
    async def verify_face(image_data):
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

        existing_staff = await StaffModel.get_staff_with_encodings()
        if existing_staff:
            import numpy as np
            import face_recognition
            # Batch compare all encodings (optimized)
            known_encodings = [np.frombuffer(s['face_encoding'], dtype=np.float64) for s in existing_staff]
            matches = face_recognition.compare_faces(known_encodings, encoding, tolerance=0.55)
            
            if any(matches):
                first_match_idx = matches.index(True)
                match_staff = existing_staff[first_match_idx]
                return False, f"Face Error: {match_staff['name']} ({match_staff['employee_code']}) already registered."
                
        return True, "Face verified successfully."

    @staticmethod
    async def add_staff(data):
        if 'name' in data: data['name'] = data['name'].upper()
        if 'employee_code' in data: data['employee_code'] = data['employee_code'].upper()
        if 'role' in data: data['role'] = data['role'].upper()

        dupes = await StaffModel.check_duplicate_details(data['contact'], data['aadhaar'], data.get('email', ''))
        if dupes:
            for d in dupes:
                if d['contact'] == data['contact']: return False, f"Contact number {data['contact']} is already registered."
                if d['aadhaar'] == data['aadhaar']: return False, f"Aadhaar {data['aadhaar']} is already registered."
                if d['email'] == data.get('email'): return False, f"Email {data['email']} is already registered."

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

        existing_staff = await StaffModel.get_staff_with_encodings()
        from face.recognition import compare_encodings
        for s in existing_staff:
            match, _ = compare_encodings(s['face_encoding'], encoding, tolerance=0.55)
            if match:
                return False, f"Face Error: {s['name']} ({s['employee_code']}) is already registered with this face."
            
        encoding_blob = encoding.tobytes()
        
        try:
            await StaffModel.add_staff(data, encoding_blob)
            return True, "Staff registered successfully."
        except Exception as e:
            if "UNIQUE" in str(e).upper():
                return False, "Employee Code already exists."
            return False, str(e)

    @staticmethod
    async def update_staff(staff_id, data):
        if 'name' in data: data['name'] = data['name'].upper()
        if 'employee_code' in data: data['employee_code'] = data['employee_code'].upper()
        if 'role' in data: data['role'] = data['role'].upper()

        dupes = await StaffModel.check_duplicate_details(data['contact'], data['aadhaar'], data.get('email', ''), exclude_id=staff_id)
        if dupes:
            for d in dupes:
                if d['contact'] == data['contact']: return False, f"Contact number {data['contact']} is already registered."
                if d['aadhaar'] == data['aadhaar']: return False, f"Aadhaar {data['aadhaar']} is already registered."
                if d['email'] == data.get('email'): return False, f"Email {data['email']} is already registered."

        try:
            await StaffModel.update_staff(staff_id, data)
            return True, "Staff details updated successfully."
        except Exception as e:
            return False, str(e)

    @staticmethod
    async def delete_staff(staff_id):
        await StaffModel.delete_staff(staff_id)
        return True, "Staff deleted."
