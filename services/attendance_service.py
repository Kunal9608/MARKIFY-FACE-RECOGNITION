from datetime import datetime
from models.attendance_model import AttendanceModel
from models.staff_model import StaffModel
from models.settings_model import SettingsModel
from face.recognition import decode_image, get_face_encoding, compare_encodings
from face.liveness import check_liveness
from utils.time_utils import is_late

class AttendanceService:
    @staticmethod
    async def process_attendance(image_data, background_tasks):
        # 1. Decode image
        frame = decode_image(image_data)
        if frame is None:
            return False, "Invalid image data.", 400

        # 2. Check Server Online status
        status = await SettingsModel.get_setting("server_status")
        if status == "offline":
            return False, "Server is currently offline.", 503

        # 3. Liveness check
        live, msg = check_liveness(frame)
        if not live:
            return False, f"Liveness check failed: {msg}", 400

        # 4. Face recognition
        try:
            encoding = get_face_encoding(frame)
        except ValueError as e:
            return False, str(e), 400
            
        if encoding is None:
            return False, "No face detected.", 400

        # 5. Compare with database (Vectorized for Speed)
        staff_list = await StaffModel.get_staff_with_encodings()
        if not staff_list:
            return False, "No staff registered in system.", 404

        import numpy as np
        import face_recognition
        
        # Batch compare all encodings at once (much faster than a loop)
        known_encodings = [np.frombuffer(s['face_encoding'], dtype=np.float64) for s in staff_list]
        distances = face_recognition.face_distance(known_encodings, encoding)
        
        # Find best match
        min_distance = np.min(distances)
        if min_distance <= 0.55: # Tolerance
            best_match_idx = np.argmin(distances)
            staff = staff_list[best_match_idx]
            best_match_id = staff['id']
            best_match_name = staff['name']
            best_match_code = staff['employee_code']
            highest_conf = 1.0 - min_distance
        else:
            return False, "Face not recognized. Please try again.", 401

        # 6. Check duplicates
        date_str = datetime.now().strftime('%Y-%m-%d')
        if await AttendanceModel.check_marked_today(best_match_id, date_str):
            return False, "Attendance already marked today", 200

        # 7. Calculate late status
        time_str = datetime.now().strftime('%H:%M:%S')
        office_time = await SettingsModel.get_setting("office_time") or "09:00"
        late_status, late_duration = is_late(time_str, office_time)

        # 8. Mark attendance
        await AttendanceModel.mark_attendance(
            best_match_id, date_str, time_str, late_status, late_duration, highest_conf
        )

        # 9. Send Real-Time Notifications (Non-Blocking)
        try:
            from services.notification_service import send_attendance_alert, send_sms_notification
            staff_data = await StaffModel.get_staff_by_id(best_match_id)
            if staff_data:
                # Email Alert
                background_tasks.add_task(
                    send_attendance_alert,
                    staff_data.get('name', 'Staff'),
                    staff_data.get('employee_code', best_match_code),
                    date_str, time_str,
                    staff_data.get('email'),
                    staff_data.get('contact'),
                    status=late_status,
                    confidence=f"{highest_conf*100:.1f}%",
                    late_duration=late_duration
                )
                # SMS Alert
                background_tasks.add_task(
                    send_sms_notification,
                    staff_data.get('name', 'Staff'),
                    staff_data.get('employee_code', best_match_code),
                    date_str, time_str,
                    staff_data.get('contact')
                )
        except Exception:
            pass

        return True, {
            "name": best_match_name,
            "date": date_str,
            "time": time_str,
            "status": late_status,
            "confidence": f"{highest_conf*100:.1f}%",
            "late_duration": late_duration
        }, 200

    @staticmethod
    async def get_dashboard_stats():
        date_str = datetime.now().strftime('%Y-%m-%d')
        return await AttendanceModel.get_daily_stats(date_str)
