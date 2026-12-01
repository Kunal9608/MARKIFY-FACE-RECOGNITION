import re
from models.settings_model import SettingsModel
from models.attendance_model import AttendanceModel
from datetime import datetime

ALLOWED_SETTINGS = {
    "server_status": {"online", "offline"},
    "camera_mode": {"manual", "auto"},
    "theme": {"light", "dark"},
}


class SettingsService:
    @staticmethod
    async def get_settings():
        all_settings = await SettingsModel.get_all_settings()
        safe_keys = ("server_status", "camera_mode", "office_time", "theme")
        return {k: all_settings[k] for k in safe_keys if k in all_settings}

    @staticmethod
    async def update_settings(data: dict):
        if not isinstance(data, dict):
            return False, "Invalid settings payload."
        for key, value in data.items():
            val = str(value).strip()
            if key in ALLOWED_SETTINGS:
                if val not in ALLOWED_SETTINGS[key]:
                    return False, f"Invalid value for {key}."
                await SettingsModel.update_setting(key, val)
            elif key == "office_time":
                if not re.match(r"^([01]\d|2[0-3]):[0-5]\d$", val):
                    return False, "Invalid office_time format (expected HH:MM)."
                await SettingsModel.update_setting(key, val)
        return True, "Settings updated successfully."

    @staticmethod
    async def reset_attendance_today():
        date_str = datetime.now().strftime('%Y-%m-%d')
        await AttendanceModel.clear_attendance(date_str)
        return True, "Today's attendance cleared."
