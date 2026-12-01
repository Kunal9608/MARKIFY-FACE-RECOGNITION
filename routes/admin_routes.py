from fastapi import APIRouter, Request, Body, Depends
from services.auth_service import AuthService
from routes.staff_routes import verify_admin
from utils.response import success_response, error_response
from utils.security import login_limiter, get_client_ip

router = APIRouter(prefix="/api")


@router.post('/login')
async def login(request: Request, username: str = Body(...), password: str = Body(...)):
    ip = get_client_ip(request)
    key = f"login:{ip}"
    if not login_limiter.is_allowed(key):
        return error_response("Too many login attempts. Please try again in 5 minutes.", 429)

    clean_user = username.strip()
    if not clean_user or len(clean_user) > 100 or not password or len(password) > 200:
        return error_response("Invalid credentials.", 401)

    success, msg = await AuthService.login(clean_user, password)
    if success:
        login_limiter.reset(key)
        request.session.clear()
        request.session['admin_logged_in'] = True
        request.session['admin_username'] = clean_user
        return success_response(message=msg)
    return error_response(message=msg, status_code=401)


@router.post('/logout')
async def logout(request: Request):
    request.session.clear()
    return success_response(message="Logged out.")


@router.post('/change_password')
async def change_password(
    request: Request,
    old_password: str = Body(...),
    new_password: str = Body(...),
    admin=Depends(verify_admin),
):
    if len(new_password) < 8 or len(new_password) > 128:
        return error_response("New password must be between 8 and 128 characters.", 422)

    username = request.session.get('admin_username', 'admin')
    success, msg = await AuthService.change_password(username, old_password, new_password)
    if success:
        return success_response(message=msg)
    return error_response(message=msg, status_code=400)
