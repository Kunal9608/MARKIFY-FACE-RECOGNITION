from fastapi import APIRouter, Request, Body, Query, BackgroundTasks, Depends
from services.attendance_service import AttendanceService
from models.attendance_model import AttendanceModel
from routes.staff_routes import verify_admin
from utils.response import success_response, error_response
from utils.security import kiosk_limiter, get_client_ip, validate_base64_image

router = APIRouter(prefix="/api")


@router.post('/mark')
async def mark_attendance(request: Request, background_tasks: BackgroundTasks, data: dict = Body(...)):
    ip = get_client_ip(request)
    if not kiosk_limiter.is_allowed(f"mark:{ip}"):
        return error_response("Too many scan requests. Please wait a moment.", 429)

    image = data.get('image')
    ok, err = validate_base64_image(image)
    if not ok:
        return error_response(err, 422)

    success, result, status_code = await AttendanceService.process_attendance(image, background_tasks)
    if success:
        return success_response(data=result, message="Attendance processed.")
    return error_response(result, status_code)


@router.get('/attendance')
async def get_attendance(
    date: str = Query(None),
    emp_id: str = Query(None),
    start: str = Query(None),
    end: str = Query(None),
    admin=Depends(verify_admin),
):
    """Flexible attendance query endpoint (Admin authenticated)."""
    if date or emp_id or start or end:
        records = await AttendanceModel.get_attendance_filtered(
            date=date, emp_id=emp_id, start=start, end=end
        )
    else:
        records = await AttendanceModel.get_all_attendance()

    return success_response(data=records)
