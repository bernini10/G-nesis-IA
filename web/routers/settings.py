from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from database import get_db
from models import User, ExchangeCredential, BotConfig
from auth import get_current_user, hash_password, verify_password
from crypto import encrypt, decrypt
import bot_manager

router = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).parent.parent / "templates"))

@router.get("/settings", response_class=HTMLResponse)
def settings_page(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    cred = db.query(ExchangeCredential).filter(ExchangeCredential.user_id == user.id).first()
    cfg  = db.query(BotConfig).filter(BotConfig.user_id == user.id).first()
    has_creds = bool(cred and cred.api_key_enc)
    running   = bot_manager.is_running(user.id)
    return templates.TemplateResponse(request=request, name="settings.html", context={"user": user, "cred": cred,
        "cfg": cfg, "has_creds": has_creds, "running": running,
        "success": request.query_params.get("success"),
        "error":   request.query_params.get("error")})

@router.post("/settings/credentials")
def save_credentials(request: Request, exchange: str = Form("bitget"),
                     api_key: str = Form(...), secret: str = Form(...),
                     passphrase: str = Form(""),
                     user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    cred = db.query(ExchangeCredential).filter(ExchangeCredential.user_id == user.id).first()
    if not cred:
        cred = ExchangeCredential(user_id=user.id)
        db.add(cred)
    cred.exchange       = exchange
    cred.api_key_enc    = encrypt(api_key.strip())
    cred.secret_enc     = encrypt(secret.strip())
    cred.passphrase_enc = encrypt(passphrase.strip())
    db.commit()
    return RedirectResponse("/settings?success=Credenciais+salvas+com+sucesso", status_code=302)

@router.post("/settings/bot")
def save_bot_config(request: Request,
                    symbol:     str   = Form("BTC/USDT:USDT"),
                    leverage:   int   = Form(5),
                    allocation: float = Form(0.40),
                    dd_stop:    float = Form(0.05),
                    ma_win:     int   = Form(50),
                    tf_ancora:  str   = Form("1h"),
                    tf_exec:    str   = Form("15m"),
                    user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    cfg = db.query(BotConfig).filter(BotConfig.user_id == user.id).first()
    if not cfg:
        cfg = BotConfig(user_id=user.id)
        db.add(cfg)
    cfg.symbol     = symbol
    cfg.leverage   = max(1, min(20, leverage))
    cfg.allocation = max(0.05, min(1.0, allocation))
    cfg.dd_stop    = max(0.01, min(0.50, dd_stop))
    cfg.ma_win     = max(10, min(200, ma_win))
    cfg.tf_ancora  = tf_ancora
    cfg.tf_exec    = tf_exec
    db.commit()
    return RedirectResponse("/settings?success=Configurações+do+bot+salvas", status_code=302)

@router.post("/settings/bot/start")
def start_bot(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    cred = db.query(ExchangeCredential).filter(ExchangeCredential.user_id == user.id).first()
    if not cred or not cred.api_key_enc:
        return RedirectResponse("/settings?error=Configure+suas+credenciais+primeiro", status_code=302)
    cfg = db.query(BotConfig).filter(BotConfig.user_id == user.id).first()
    if not cfg:
        return RedirectResponse("/settings?error=Configure+o+bot+primeiro", status_code=302)
    cfg.is_running = True
    db.commit()
    bot_manager.start_bot(user.id)
    return RedirectResponse("/dashboard?success=Bot+iniciado", status_code=302)

@router.post("/settings/bot/stop")
def stop_bot(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    cfg = db.query(BotConfig).filter(BotConfig.user_id == user.id).first()
    if cfg:
        cfg.is_running = False
        db.commit()
    bot_manager.stop_bot(user.id)
    return RedirectResponse("/dashboard?success=Bot+parado", status_code=302)

@router.post("/settings/password")
def change_password(request: Request, current: str = Form(...), new_pass: str = Form(...),
                    confirm: str = Form(...),
                    user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if new_pass != confirm:
        return RedirectResponse("/settings?error=Senhas+não+coincidem", status_code=302)
    if not verify_password(current, user.password_hash):
        return RedirectResponse("/settings?error=Senha+atual+incorreta", status_code=302)
    if len(new_pass) < 8:
        return RedirectResponse("/settings?error=Senha+mínima+8+caracteres", status_code=302)
    user.password_hash = hash_password(new_pass)
    db.commit()
    return RedirectResponse("/settings?success=Senha+alterada+com+sucesso", status_code=302)
