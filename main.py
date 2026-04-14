from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from routes.attendance_routes import router as attendance_router
from routes.settings_routes import router as settings_router
from dotenv import load_dotenv
import os

load_dotenv()

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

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

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    context = {"request": request, "theme": getattr(request.state, 'theme', 'dark')}
    return templates.TemplateResponse(request=request, name="attendance/index.html", context=context)

# Register APIRouters
app.include_router(attendance_router)
app.include_router(settings_router)

if __name__ == '__main__':
    import uvicorn
    print("\n" + "="*50)
    print("🚀 FACE ATTENDANCE SYSTEM - KIOSK TERMINAL")
    print("🔗 PREVIEW LINK: http://localhost:3001")
    print("="*50 + "\n")
    uvicorn.run(app, host='0.0.0.0', port=3001)
