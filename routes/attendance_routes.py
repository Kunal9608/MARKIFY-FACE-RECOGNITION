from fastapi import APIRouter, Request, Body, Query, BackgroundTasks
from services.attendance_service import AttendanceService
from models.attendance_model import AttendanceModel
from utils.response import success_response, error_response

router = APIRouter(prefix="/api")

@router.post('/mark')
async def mark_attendance(request: Request, background_tasks: BackgroundTasks, data: dict = Body(...)):
    image = data.get('image')
    if not image:
        return error_response("Missing image data", 422)
    success, result, status_code = await AttendanceService.process_attendance(image, background_tasks)
    if success:
        return success_response(data=result, message="Attendance processed.")
    else:
        return error_response(result, status_code)

@router.get('/attendance')
async def get_attendance(
    date: str = Query(None),
    emp_id: str = Query(None),
    start: str = Query(None),
    end: str = Query(None)
):
    """
    Flexible attendance query endpoint.
    """
    if date or emp_id or start or end:
        records = await AttendanceModel.get_attendance_filtered(
            date=date, emp_id=emp_id, start=start, end=end
        )
    else:
        records = await AttendanceModel.get_all_attendance()

    return success_response(data=records)
