"""
Gênesis IA — Plataforma Web
FastAPI + SQLAlchemy + Jinja2
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from fastapi import FastAPI, Request, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from contextlib import asynccontextmanager

from database import engine, SessionLocal
import models
from auth import get_current_user_optional
from routers import auth, dashboard, settings, admin, ws

@asynccontextmanager
async def lifespan(app: FastAPI):
    import fcntl, os
    models.Base.metadata.create_all(bind=engine)
    # File lock garante que apenas UM worker inicia os bots
    lock_path = Path(__file__).parent.parent / "logs" / "startup.lock"
    lock_path.parent.mkdir(exist_ok=True)
    lock_file = open(lock_path, "w")
    got_lock = False
    try:
        fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        got_lock = True
    except OSError:
        pass
    if got_lock:
        from bot_manager import restart_all_from_db
        db = SessionLocal()
        try:
            restart_all_from_db(db)
        finally:
            db.close()
    yield
    if got_lock:
        try: fcntl.flock(lock_file, fcntl.LOCK_UN)
        except: pass
    lock_file.close()

app = FastAPI(title="Gênesis IA", lifespan=lifespan)

# Static files
static_path = Path(__file__).parent / "static"
static_path.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_path)), name="static")

templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))

# Routers
app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(settings.router)
app.include_router(admin.router)
app.include_router(ws.router)

@app.get("/", response_class=HTMLResponse)
def landing(request: Request, user=Depends(get_current_user_optional)):
    if user:
        return RedirectResponse("/dashboard", status_code=302)
    return templates.TemplateResponse(request=request, name="landing.html", context={})

@app.get("/health")
def health():
    return {"status": "ok"}
