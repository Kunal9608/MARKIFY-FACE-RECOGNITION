from fastapi import APIRouter, Request, Body, Depends
from services.settings_service import SettingsService
from utils.response import success_response, error_response
from routes.staff_routes import verify_admin

router = APIRouter(prefix="/api/settings")

@router.get('')
async def get_settings():
    return success_response(data=await SettingsService.get_settings())

@router.post('')
async def update_settings(request: Request, data: dict = Body(...), admin=Depends(verify_admin)):
    success, msg = await SettingsService.update_settings(data)
    if not success:
        return error_response(msg, 400)
    return success_response(message=msg)

@router.post('/reset_attendance')
async def reset_attendance(request: Request, admin=Depends(verify_admin)):
    success, msg = await SettingsService.reset_attendance_today()
    return success_response(message=msg)
