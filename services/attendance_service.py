from datetime import datetime
from models.attendance_model import AttendanceModel
from models.staff_model import StaffModel
from models.settings_model import SettingsModel
from face.recognition import decode_image, get_face_encoding
from face.liveness import check_liveness
from utils.time_utils import is_late


class AttendanceService:
    @staticmethod
    async def process_attendance(
        image_data,
        background_tasks,
        tenant_id: str = "default",
        office_time_override: str | None = None,
        server_status_override: str | None = None,
    ):
        # 1. Decode image
        frame = decode_image(image_data)
        if frame is None:
            return False, "Invalid image data.", 400

        # 2. Check Server / Client Online status
        status = server_status_override or await SettingsModel.get_setting("server_status")
        if status == "offline":
            return False, "Attendance terminal is currently offline.", 503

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

        # 5. Compare with tenant-scoped database (Encrypted at rest, decrypted in memory)
        staff_list = await StaffModel.get_staff_with_encodings(tenant_id=tenant_id)
        if not staff_list:
            return False, "No staff registered for this client.", 404

        import numpy as np
        try:
            import face_recognition
        except ImportError:
            from face import fr_engine as face_recognition

        known_encodings = [np.frombuffer(s['face_encoding'], dtype=np.float64) for s in staff_list]
        distances = face_recognition.face_distance(known_encodings, encoding)

        min_distance = np.min(distances)
        if min_distance <= 0.55:
            best_match_idx = np.argmin(distances)
            staff = staff_list[best_match_idx]
            best_match_id = staff['id']
            best_match_name = staff['name']
            best_match_code = staff['employee_code']
            highest_conf = 1.0 - min_distance
        else:
            return False, "Face not recognized. Please try again.", 401

        # 6. Check duplicates within tenant
        date_str = datetime.now().strftime('%Y-%m-%d')
        if await AttendanceModel.check_marked_today(best_match_id, date_str, tenant_id=tenant_id):
            return False, "Attendance already marked today", 200

        # 7. Calculate late status using tenant office_time
        time_str = datetime.now().strftime('%H:%M:%S')
        office_time = office_time_override or await SettingsModel.get_setting("office_time") or "09:00"
        late_status, late_duration = is_late(time_str, office_time)

        # 8. Mark attendance
        await AttendanceModel.mark_attendance(
            best_match_id, date_str, time_str, late_status, late_duration, highest_conf, tenant_id=tenant_id
        )

        # 9. Send Real-Time Notifications (Non-Blocking)
        try:
            from services.notification_service import send_attendance_alert
            staff_data = await StaffModel.get_staff_by_id(best_match_id, tenant_id=tenant_id)
            if staff_data:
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
        except Exception:
            pass

        return True, {
            "tenant_id": tenant_id,
            "employee_code": best_match_code,
            "name": best_match_name,
            "date": date_str,
            "time": time_str,
            "status": late_status,
            "confidence": f"{highest_conf*100:.1f}%",
            "late_duration": late_duration,
        }, 200

    @staticmethod
    async def get_dashboard_stats(tenant_id: str = "default"):
        date_str = datetime.now().strftime('%Y-%m-%d')
        return await AttendanceModel.get_daily_stats(date_str, tenant_id=tenant_id)
