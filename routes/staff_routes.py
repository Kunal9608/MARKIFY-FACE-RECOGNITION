from fastapi import APIRouter, Request, Body, Path, Depends, BackgroundTasks, HTTPException
from services.staff_service import StaffService
from utils.response import success_response, error_response
from utils.security import validate_base64_image

router = APIRouter(prefix="/api/staff")


async def verify_admin(request: Request):
    if "session" not in request.scope or not request.session.get('admin_logged_in'):
        raise HTTPException(status_code=401, detail="Unauthorized")
    return True


@router.get('')
async def get_staff(admin=Depends(verify_admin)):
    staff_list = await StaffService.get_all_staff()
    return success_response(data=staff_list)


@router.post('/verify_face')
async def verify_face(request: Request, data: dict = Body(...), admin=Depends(verify_admin)):
    image = data.get('image')
    ok, err = validate_base64_image(image)
    if not ok:
        return error_response(err, 422)
    success, msg = await StaffService.verify_face(image)
    if success:
        return success_response(message=msg)
    return error_response(msg, 400)


@router.post('/verify_details')
async def verify_details(request: Request, data: dict = Body(...), admin=Depends(verify_admin)):
    details = data.get('details')
    if not isinstance(details, dict) or not details:
        return error_response("Missing details", 422)
    success, msg = await StaffService.verify_details(details)
    if success:
        return success_response(message=msg)
    return error_response(msg, 400)


@router.post('')
async def add_staff(request: Request, background_tasks: BackgroundTasks, data: dict = Body(...), admin=Depends(verify_admin)):
    ok, err = validate_base64_image(data.get('image', ''))
    if not ok:
        return error_response(err, 422)
    success, msg = await StaffService.add_staff(data)
    if success:
        try:
            from services.notification_service import send_welcome_email
            background_tasks.add_task(
                send_welcome_email,
                name=data.get('name', ''),
                emp_id=data.get('employee_code', ''),
                role=data.get('role', ''),
                dob=data.get('dob', ''),
                contact=data.get('contact', ''),
                email=data.get('email', '')
            )
        except Exception:
            pass
        return success_response(message=msg)
    return error_response(msg, 400)


@router.delete('/{staff_id}')
async def delete_staff(staff_id: int = Path(..., ge=1), admin=Depends(verify_admin)):
    success, msg = await StaffService.delete_staff(staff_id)
    return success_response(message=msg)


@router.put('/{staff_id}')
async def update_staff(staff_id: int = Path(..., ge=1), data: dict = Body(...), admin=Depends(verify_admin)):
    success, msg = await StaffService.update_staff(staff_id, data)
    if success:
        return success_response(message=msg)
    return error_response(msg, 400)
