from fastapi import APIRouter, Request, Body
from services.auth_service import AuthService
from utils.response import success_response, error_response

router = APIRouter(prefix="/api")

@router.post('/login')
async def login(request: Request, username: str = Body(...), password: str = Body(...)):
    success, msg = await AuthService.login(username, password)
    if success:
        request.session['admin_logged_in'] = True
        return success_response(message=msg)
    return error_response(message=msg, status_code=401)

@router.post('/logout')
async def logout(request: Request):
    request.session.pop('admin_logged_in', None)
    return success_response(message="Logged out.")

@router.post('/change_password')
async def change_password(request: Request, old_password: str = Body(...), new_password: str = Body(...), username: str = Body('admin')):
    if not request.session.get('admin_logged_in'):
        return error_response("Unauthorized", 401)
        
    success, msg = await AuthService.change_password(username, old_password, new_password)
    if success:
        return success_response(message=msg)
    return error_response(message=msg)
