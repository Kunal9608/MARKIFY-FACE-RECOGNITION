import re
import datetime
from fastapi import APIRouter, Request, Body, Query, Path, Response, BackgroundTasks, Depends, HTTPException
from models.api_key_model import ApiKeyModel
from models.attendance_model import AttendanceModel
from services.attendance_service import AttendanceService
from services.staff_service import StaffService
from services.report_service import ReportService
from utils.response import success_response, error_response
from utils.security import kiosk_limiter, get_client_ip, validate_base64_image

router = APIRouter(prefix="/api/v1", tags=["External Multi-Client API v1"])


def _extract_api_key(request: Request) -> str:
    api_key = request.headers.get("x-api-key", "").strip()
    if not api_key:
        auth = request.headers.get("authorization", "")
        if auth.lower().startswith("bearer "):
            api_key = auth[7:].strip()
    return api_key


def require_scope(scope: str | None = None):
    async def _dependency(request: Request):
        raw_key = _extract_api_key(request)
        if not raw_key:
            raise HTTPException(status_code=401, detail="Missing X-API-Key header.")
        client = await ApiKeyModel.verify_key(raw_key)
        if not client:
            raise HTTPException(status_code=401, detail="Invalid or revoked API key.")
        if scope and scope not in client.get("scopes", []):
            raise HTTPException(status_code=403, detail=f"API key lacks required scope: {scope}")
        return client
    return _dependency


@router.get("/health")
async def v1_health(client=Depends(require_scope(None))):
    return success_response(data={
        "client_name": client["client_name"],
        "tenant_id": client["tenant_id"],
        "scopes": client["scopes"],
        "server_status": client["server_status"],
        "office_time": client["office_time"],
    }, message="API key is valid.")


# ── Kiosk Face Verification & Attendance Mark ──────────────────────────────
@router.post("/mark")
async def v1_mark_attendance(
    request: Request,
    background_tasks: BackgroundTasks,
    data: dict = Body(...),
    client=Depends(require_scope("mark")),
):
    ip = get_client_ip(request)
    tenant_id = client["tenant_id"]
    if not kiosk_limiter.is_allowed(f"v1mark:{tenant_id}:{ip}"):
        return error_response("Too many scan requests. Please wait a moment.", 429)

    image = data.get("image")
    ok, err = validate_base64_image(image)
    if not ok:
        return error_response(err, 422)

    success, result, status_code = await AttendanceService.process_attendance(
        image,
        background_tasks,
        tenant_id=tenant_id,
        office_time_override=client.get("office_time"),
        server_status_override=client.get("server_status"),
    )
    if success:
        return success_response(data=result, message="Attendance processed.")
    return error_response(result, status_code)


# ── Real-Time Attendance & Reports ─────────────────────────────────────────
@router.get("/attendance")
async def v1_get_attendance(
    date: str = Query(None),
    emp_id: str = Query(None),
    start: str = Query(None),
    end: str = Query(None),
    limit: int = Query(None, ge=1, le=1000),
    client=Depends(require_scope("attendance:read")),
):
    tenant_id = client["tenant_id"]
    if date or emp_id or start or end or limit:
        records = await AttendanceModel.get_attendance_filtered(
            date=date, emp_id=emp_id, start=start, end=end, limit=limit, tenant_id=tenant_id
        )
    else:
        records = await AttendanceModel.get_all_attendance(tenant_id=tenant_id)
    return success_response(data=records)


@router.get("/reports/dashboard")
async def v1_dashboard(client=Depends(require_scope("reports:read"))):
    stats = await AttendanceService.get_dashboard_stats(tenant_id=client["tenant_id"])
    return success_response(data=stats)


@router.get("/reports/activity")
async def v1_activity(limit: int = Query(10, ge=1, le=50), client=Depends(require_scope("reports:read"))):
    data = await AttendanceModel.get_recent_activity(limit=limit, tenant_id=client["tenant_id"])
    return success_response(data=data)


@router.get("/reports/trend")
async def v1_trend(client=Depends(require_scope("reports:read"))):
    data = await AttendanceModel.get_7_day_trend(tenant_id=client["tenant_id"])
    return success_response(data=data)


@router.get("/reports/analytics")
async def v1_analytics(client=Depends(require_scope("reports:read"))):
    tenant_id = client["tenant_id"]
    return success_response(data={
        "employee_stats": await AttendanceModel.get_employee_analytics(tenant_id=tenant_id),
        "top_late": await AttendanceModel.get_top_late_employees(5, tenant_id=tenant_id),
        "weekly_summary": await AttendanceModel.get_weekly_summary(tenant_id=tenant_id),
        "monthly_summary": await AttendanceModel.get_monthly_summary(tenant_id=tenant_id),
    })


@router.get("/reports/csv")
async def v1_csv(date: str = Query(None), client=Depends(require_scope("reports:read"))):
    csv_data = await ReportService.generate_csv(date, tenant_id=client["tenant_id"])
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=attendance_report.csv"},
    )


@router.get("/reports/pdf")
async def v1_pdf(
    emp_id: str = Query(None),
    start: str = Query(None),
    end: str = Query(None),
    date: str = Query(None),
    client=Depends(require_scope("reports:read")),
):
    try:
        from services.pdf_service import generate_daily_pdf, generate_individual_pdf
        tenant_id = client["tenant_id"]
        if emp_id and start and end:
            safe_id = re.sub(r"[^A-Za-z0-9_-]", "", emp_id)
            safe_start = re.sub(r"[^0-9-]", "", start)
            safe_end = re.sub(r"[^0-9-]", "", end)
            buf = await generate_individual_pdf(emp_id, start, end, tenant_id=tenant_id)
            filename = f"report_{safe_id}_{safe_start}_to_{safe_end}.pdf"
        else:
            target_date = date or datetime.date.today().isoformat()
            safe_date = re.sub(r"[^0-9-]", "", target_date)
            buf = await generate_daily_pdf(target_date, tenant_id=tenant_id)
            filename = f"attendance_{safe_date}.pdf"
        return Response(
            content=buf.read(),
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )
    except Exception:
        return error_response("PDF generation failed.", 500)


# ── Tenant-Scoped Staff Management ─────────────────────────────────────────
@router.get("/staff")
async def v1_list_staff(client=Depends(require_scope("staff:read"))):
    staff_list = await StaffService.get_all_staff(tenant_id=client["tenant_id"])
    return success_response(data=staff_list)


@router.post("/staff/verify_face")
async def v1_verify_face(data: dict = Body(...), client=Depends(require_scope("staff:write"))):
    image = data.get("image")
    ok, err = validate_base64_image(image)
    if not ok:
        return error_response(err, 422)
    success, msg = await StaffService.verify_face(image, tenant_id=client["tenant_id"])
    if success:
        return success_response(message=msg)
    return error_response(msg, 400)


@router.post("/staff/verify_details")
async def v1_verify_details(data: dict = Body(...), client=Depends(require_scope("staff:write"))):
    details = data.get("details")
    if not isinstance(details, dict) or not details:
        return error_response("Missing details", 422)
    success, msg = await StaffService.verify_details(details, tenant_id=client["tenant_id"])
    if success:
        return success_response(message=msg)
    return error_response(msg, 400)


@router.post("/staff")
async def v1_add_staff(
    background_tasks: BackgroundTasks,
    data: dict = Body(...),
    client=Depends(require_scope("staff:write")),
):
    ok, err = validate_base64_image(data.get("image", ""))
    if not ok:
        return error_response(err, 422)
    success, msg = await StaffService.add_staff(data, tenant_id=client["tenant_id"])
    if success:
        try:
            from services.notification_service import send_welcome_email
            background_tasks.add_task(
                send_welcome_email,
                name=data.get("name", ""),
                emp_id=data.get("employee_code", ""),
                role=data.get("role", ""),
                dob=data.get("dob", ""),
                contact=data.get("contact", ""),
                email=data.get("email", ""),
            )
        except Exception:
            pass
        return success_response(message=msg)
    return error_response(msg, 400)


@router.put("/staff/{staff_id}")
async def v1_update_staff(
    staff_id: int = Path(..., ge=1),
    data: dict = Body(...),
    client=Depends(require_scope("staff:write")),
):
    success, msg = await StaffService.update_staff(staff_id, data, tenant_id=client["tenant_id"])
    if success:
        return success_response(message=msg)
    return error_response(msg, 400)


@router.delete("/staff/{staff_id}")
async def v1_delete_staff(
    staff_id: int = Path(..., ge=1),
    client=Depends(require_scope("staff:write")),
):
    success, msg = await StaffService.delete_staff(staff_id, tenant_id=client["tenant_id"])
    if success:
        return success_response(message=msg)
    return error_response(msg, 404)
