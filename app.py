from fastapi import FastAPI, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from routes.admin_routes import router as admin_router
from routes.staff_routes import router as staff_router
from routes.settings_routes import router as settings_router
from routes.report_routes import router as report_router
from routes.attendance_routes import router as attendance_router
from dotenv import load_dotenv
import logging
import os

load_dotenv()
logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(name)s %(levelname)s: %(message)s')

app = FastAPI()
app.add_middleware(SessionMiddleware, secret_key=os.getenv('ADMIN_SECRET_KEY', 'face_attendance_admin_super_secret'), max_age=1800)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Global Template Injector (FastAPI style)
@app.middleware("http")
async def add_global_theme(request: Request, call_next):
    from models.settings_model import SettingsModel
    try:
        theme = await SettingsModel.get_setting("theme") or "dark"
    except Exception:
        theme = "dark"
    request.state.theme = theme
    response = await call_next(request)
    return response

def get_context(request: Request, **kwargs):
    context = {"request": request, "theme": getattr(request.state, 'theme', 'dark')}
    context.update(kwargs)
    return context

async def login_required(request: Request):
    if not request.session.get('admin_logged_in'):
        raise HTTPException(status_code=303, detail="Not logged in", headers={"Location": "/login"})
    return True

# Exception handler for redirection
from fastapi.responses import Response

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    if exc.status_code == 303:
        return RedirectResponse(url=exc.headers.get("Location"))
    return JSONResponse(content={"detail": exc.detail}, status_code=exc.status_code)

@app.get("/", response_class=RedirectResponse)
async def root():
    return RedirectResponse(url="/login")

@app.get("/login", response_class=HTMLResponse)
async def login(request: Request):
    if request.session.get('admin_logged_in'):
        return RedirectResponse(url="/dashboard")
    return templates.TemplateResponse(request=request, name="admin/login.html", context=get_context(request))

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request, _=Depends(login_required)):
    return templates.TemplateResponse(request=request, name="admin/dashboard.html", context=get_context(request))

@app.get("/staff", response_class=HTMLResponse)
async def staff(request: Request, _=Depends(login_required)):
    return templates.TemplateResponse(request=request, name="admin/staff.html", context=get_context(request))

@app.get("/add_staff", response_class=HTMLResponse)
async def add_staff(request: Request, _=Depends(login_required)):
    return templates.TemplateResponse(request=request, name="admin/add_staff.html", context=get_context(request))

@app.get("/data", response_class=HTMLResponse)
async def data(request: Request, _=Depends(login_required)):
    return templates.TemplateResponse(request=request, name="admin/data.html", context=get_context(request))

@app.get("/analytics", response_class=HTMLResponse)
async def analytics(request: Request, _=Depends(login_required)):
    return templates.TemplateResponse(request=request, name="admin/analytics.html", context=get_context(request))

@app.get("/settings", response_class=HTMLResponse)
async def settings_page(request: Request, _=Depends(login_required)):
    return templates.TemplateResponse(request=request, name="admin/settings.html", context=get_context(request))

# Register APIRouters
app.include_router(admin_router)
app.include_router(staff_router)
app.include_router(settings_router)
app.include_router(report_router)
app.include_router(attendance_router)

if __name__ == '__main__':
    import uvicorn
    print("\n" + "="*50)
    print("🚀 FACE ATTENDANCE SYSTEM - ADMIN DASHBOARD")
    print("🔗 PREVIEW LINK: http://localhost:3000")
    print("="*50 + "\n")
    uvicorn.run(app, host='0.0.0.0', port=3000)
