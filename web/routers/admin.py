from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from database import get_db
from models import User, BotConfig, Trade
from auth import require_admin
import bot_manager

router = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).parent.parent / "templates"))

@router.get("/admin", response_class=HTMLResponse)
def admin_panel(request: Request, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    users   = db.query(User).order_by(User.created_at.desc()).all()
    configs = db.query(BotConfig).all()
    cfg_map = {c.user_id: c for c in configs}
    running = {uid: bot_manager.is_running(uid) for uid in [u.id for u in users]}
    total_trades = db.query(Trade).count()
    total_pnl    = sum(t.pnl for t in db.query(Trade).all())
    return templates.TemplateResponse(request=request, name="admin.html", context={"admin": admin, "users": users,
        "cfg_map": cfg_map, "running": running,
        "total_trades": total_trades, "total_pnl": round(total_pnl, 4)})

@router.post("/admin/user/{user_id}/toggle")
def toggle_user(user_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if user and user.id != admin.id:
        user.is_active = not user.is_active
        if not user.is_active:
            bot_manager.stop_bot(user_id)
        db.commit()
    return RedirectResponse("/admin", status_code=302)

@router.post("/admin/user/{user_id}/stop_bot")
def admin_stop_bot(user_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    cfg = db.query(BotConfig).filter(BotConfig.user_id == user_id).first()
    if cfg:
        cfg.is_running = False
        db.commit()
    bot_manager.stop_bot(user_id)
    return RedirectResponse("/admin", status_code=302)

@router.post("/admin/user/{user_id}/make_admin")
def make_admin(user_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        user.is_admin = not user.is_admin
        db.commit()
    return RedirectResponse("/admin", status_code=302)
