import asyncio
import logging
import os
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from fastapi import FastAPI, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

from database.init_db import DB_PATH, init_db
from routes.admin_routes import router as admin_router
from routes.api_keys_routes import router as api_keys_router
from routes.attendance_routes import router as attendance_router
from routes.report_routes import router as report_router
from routes.settings_routes import router as settings_router
from routes.staff_routes import router as staff_router
from routes.v1_routes import router as v1_router
from utils.crypto import get_session_secret
from utils.security import apply_security_headers

load_dotenv()
logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(name)s %(levelname)s: %(message)s')

templates = Jinja2Templates(directory="templates")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    if not os.path.exists(DB_PATH):
        init_db()
    from models.staff_model import StaffModel
    await StaffModel.migrate_plaintext_records()
    yield


async def _inject_theme_and_security_headers(request: Request, call_next):
    from models.settings_model import SettingsModel
    try:
        theme = await SettingsModel.get_setting("theme") or "dark"
    except Exception:
        theme = "dark"
    request.state.theme = theme
    response = await call_next(request)
    return apply_security_headers(response, request.url.path)


def get_context(request: Request, **kwargs):
    context = {"request": request, "theme": getattr(request.state, "theme", "dark")}
    context.update(kwargs)
    return context


async def login_required(request: Request):
    if not request.session.get("admin_logged_in"):
        raise HTTPException(status_code=303, detail="Not logged in", headers={"Location": "/login"})
    return True


def _register_admin_routes(target_app: FastAPI, include_root_redirect: bool = True):
    target_app.add_middleware(
        SessionMiddleware,
        secret_key=get_session_secret(),
        max_age=1800,
        same_site="lax",
        https_only=os.getenv("HTTPS_ONLY", "false").lower() == "true",
    )

    @target_app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        if exc.status_code == 303:
            return RedirectResponse(url=exc.headers.get("Location"))
        return JSONResponse(content={"detail": exc.detail}, status_code=exc.status_code)

    if include_root_redirect:
        @target_app.get("/", response_class=RedirectResponse)
        async def admin_root():
            return RedirectResponse(url="/login")
    else:
        @target_app.get("/admin", response_class=RedirectResponse)
        async def admin_alias():
            return RedirectResponse(url="/login")

    @target_app.get("/login", response_class=HTMLResponse)
    async def login_page(request: Request):
        if request.session.get("admin_logged_in"):
            return RedirectResponse(url="/dashboard")
        return templates.TemplateResponse(request=request, name="admin/login.html", context=get_context(request))

    @target_app.get("/dashboard", response_class=HTMLResponse)
    async def dashboard_page(request: Request, _=Depends(login_required)):
        return templates.TemplateResponse(request=request, name="admin/dashboard.html", context=get_context(request))

    @target_app.get("/staff", response_class=HTMLResponse)
    async def staff_page(request: Request, _=Depends(login_required)):
        return templates.TemplateResponse(request=request, name="admin/staff.html", context=get_context(request))

    @target_app.get("/add_staff", response_class=HTMLResponse)
    async def add_staff_page(request: Request, _=Depends(login_required)):
        return templates.TemplateResponse(request=request, name="admin/add_staff.html", context=get_context(request))

    @target_app.get("/data", response_class=HTMLResponse)
    async def data_page(request: Request, _=Depends(login_required)):
        return templates.TemplateResponse(request=request, name="admin/data.html", context=get_context(request))

    @target_app.get("/analytics", response_class=HTMLResponse)
    async def analytics_page(request: Request, _=Depends(login_required)):
        return templates.TemplateResponse(request=request, name="admin/analytics.html", context=get_context(request))

    @target_app.get("/settings", response_class=HTMLResponse)
    async def settings_page(request: Request, _=Depends(login_required)):
        return templates.TemplateResponse(request=request, name="admin/settings.html", context=get_context(request))

    @target_app.get("/api_keys", response_class=HTMLResponse)
    async def api_keys_page(request: Request, _=Depends(login_required)):
        return templates.TemplateResponse(request=request, name="admin/api_keys.html", context=get_context(request))

    target_app.include_router(admin_router)
    target_app.include_router(staff_router)
    target_app.include_router(settings_router)
    target_app.include_router(report_router)
    target_app.include_router(attendance_router)
    target_app.include_router(api_keys_router)
    target_app.include_router(v1_router)


# ========================================================
# 1. KIOSK TERMINAL APP (LOCAL PORT 3001)
# ========================================================
kiosk_app = FastAPI(title="Markify Kiosk Terminal", lifespan=lifespan)
kiosk_app.mount("/static", StaticFiles(directory="static"), name="static")
kiosk_app.middleware("http")(_inject_theme_and_security_headers)


@kiosk_app.get("/", response_class=HTMLResponse)
async def kiosk_index(request: Request):
    return templates.TemplateResponse(request=request, name="attendance/index.html", context=get_context(request))


kiosk_app.include_router(attendance_router)
kiosk_app.include_router(settings_router)
kiosk_app.include_router(v1_router)


# ========================================================
# 2. ADMIN DASHBOARD APP (LOCAL PORT 3000)
# ========================================================
admin_app = FastAPI(title="Markify Admin Dashboard", lifespan=lifespan)
admin_app.mount("/static", StaticFiles(directory="static"), name="static")
admin_app.middleware("http")(_inject_theme_and_security_headers)
_register_admin_routes(admin_app, include_root_redirect=True)


# ========================================================
# 3. UNIFIED CLOUD APP (SINGLE $PORT FOR RENDER / RAILWAY / DOCKER)
# ========================================================
cloud_app = FastAPI(title="Markify Platform", lifespan=lifespan)
cloud_app.mount("/static", StaticFiles(directory="static"), name="static")
cloud_app.middleware("http")(_inject_theme_and_security_headers)


@cloud_app.get("/", response_class=HTMLResponse)
async def cloud_kiosk_index(request: Request):
    return templates.TemplateResponse(request=request, name="attendance/index.html", context=get_context(request))


_register_admin_routes(cloud_app, include_root_redirect=False)

# Default ASGI export (supports `uvicorn main:app --host 0.0.0.0 --port $PORT`)
app = cloud_app


# ========================================================
# UNIFIED LAUNCHER (DUAL 3000 & 3001 LOCALLY, OR $PORT IN CLOUD)
# ========================================================
async def serve():
    import uvicorn

    cloud_port = os.getenv("PORT")
    if cloud_port:
        port = int(cloud_port)
        server = uvicorn.Server(uvicorn.Config(cloud_app, host="0.0.0.0", port=port, log_level="info"))
        print("\n" + "=" * 56)
        print(f"MARKIFY.AI - CLOUD UNIFIED MODE (PORT {port})")
        print(f"KIOSK TERMINAL  : http://0.0.0.0:{port}/")
        print(f"ADMIN DASHBOARD : http://0.0.0.0:{port}/login")
        print(f"EXTERNAL API v1 : http://0.0.0.0:{port}/api/v1/health")
        print("=" * 56 + "\n")
        await server.serve()
        return

    admin_port = int(os.getenv("ADMIN_PORT", "3000"))
    kiosk_port = int(os.getenv("KIOSK_PORT", "3001"))

    admin_server = uvicorn.Server(uvicorn.Config(admin_app, host="0.0.0.0", port=admin_port, log_level="info"))
    kiosk_server = uvicorn.Server(uvicorn.Config(kiosk_app, host="0.0.0.0", port=kiosk_port, log_level="info"))

    print("\n" + "=" * 56)
    print("MARKIFY.AI - UNIFIED BIOMETRIC ATTENDANCE PLATFORM")
    print(f"ADMIN DASHBOARD : http://localhost:{admin_port}")
    print(f"KIOSK TERMINAL  : http://localhost:{kiosk_port}")
    print(f"EXTERNAL API v1 : http://localhost:{kiosk_port}/api/v1/health")
    print("=" * 56 + "\n")

    await asyncio.gather(admin_server.serve(), kiosk_server.serve())


if __name__ == "__main__":
    try:
        asyncio.run(serve())
    except KeyboardInterrupt:
        pass
