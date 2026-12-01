from fastapi import APIRouter, Request, Response, Depends, Query
from services.report_service import ReportService
from services.attendance_service import AttendanceService
from utils.response import error_response, success_response
from routes.staff_routes import verify_admin

router = APIRouter(prefix="/api/reports")

@router.get('/csv')
async def download_csv(request: Request, date: str = Query(None), admin=Depends(verify_admin)):
    csv_data = await ReportService.generate_csv(date)
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=attendance_report.csv"}
    )

@router.get('/pdf')
async def download_pdf(request: Request, emp_id: str = Query(None), start: str = Query(None), end: str = Query(None), date: str = Query(None), admin=Depends(verify_admin)):
    try:
        from services.pdf_service import generate_daily_pdf, generate_individual_pdf
        import re
        if emp_id and start and end:
            safe_id = re.sub(r"[^A-Za-z0-9_-]", "", emp_id)
            safe_start = re.sub(r"[^0-9-]", "", start)
            safe_end = re.sub(r"[^0-9-]", "", end)
            buf = await generate_individual_pdf(emp_id, start, end)
            filename = f"report_{safe_id}_{safe_start}_to_{safe_end}.pdf"
        else:
            target_date = date or __import__('datetime').date.today().isoformat()
            safe_date = re.sub(r"[^0-9-]", "", target_date)
            buf = await generate_daily_pdf(target_date)
            filename = f"attendance_{safe_date}.pdf"

        return Response(
            content=buf.read(),
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except Exception:
        return error_response("PDF generation failed.", 500)

@router.get('/dashboard')
async def get_dashboard_stats(request: Request, admin=Depends(verify_admin)):
    stats = await AttendanceService.get_dashboard_stats()
    return success_response(data=stats)

@router.get('/trend')
async def get_trend(request: Request, admin=Depends(verify_admin)):
    from models.attendance_model import AttendanceModel
    return success_response(data=await AttendanceModel.get_7_day_trend())

@router.get('/activity')
async def get_activity(request: Request, admin=Depends(verify_admin)):
    from models.attendance_model import AttendanceModel
    return success_response(data=await AttendanceModel.get_recent_activity())

@router.get('/analytics')
async def get_analytics(request: Request, admin=Depends(verify_admin)):
    from models.attendance_model import AttendanceModel
    return success_response(data={
        "employee_stats":   await AttendanceModel.get_employee_analytics(),
        "top_late":         await AttendanceModel.get_top_late_employees(5),
        "weekly_summary":   await AttendanceModel.get_weekly_summary(),
        "monthly_summary":  await AttendanceModel.get_monthly_summary(),
    })

@router.get('/weekly')
async def get_weekly(request: Request, admin=Depends(verify_admin)):
    from models.attendance_model import AttendanceModel
    return success_response(data=await AttendanceModel.get_weekly_summary())

@router.get('/monthly')
async def get_monthly(request: Request, admin=Depends(verify_admin)):
    from models.attendance_model import AttendanceModel
    return success_response(data=await AttendanceModel.get_monthly_summary())
