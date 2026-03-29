from models.settings_model import SettingsModel
from models.attendance_model import AttendanceModel
from datetime import datetime

class SettingsService:
    @staticmethod
    async def get_settings():
        return await SettingsModel.get_all_settings()
        
    @staticmethod
    async def update_settings(data):
        for key, value in data.items():
            await SettingsModel.update_setting(key, value)
        return True, "Settings updated successfully."

    @staticmethod
    async def reset_attendance_today():
        date_str = datetime.now().strftime('%Y-%m-%d')
        await AttendanceModel.clear_attendance(date_str)
        return True, "Today's attendance cleared."
