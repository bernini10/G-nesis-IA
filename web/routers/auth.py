from fastapi import APIRouter, Depends, HTTPException, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from datetime import timedelta
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from database import get_db
from models import User, BotConfig
from auth import hash_password, verify_password, create_access_token, get_current_user_optional

router = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).parent.parent / "templates"))

@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request, user=Depends(get_current_user_optional)):
    if user:
        return RedirectResponse("/dashboard", status_code=302)
    return templates.TemplateResponse(request=request, name="login.html", context={"error": None})

@router.post("/login", response_class=HTMLResponse)
def login(request: Request, email: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == email.lower().strip()).first()
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(request=request, name="login.html", context={"error": "E-mail ou senha incorretos"})
    token = create_access_token({"sub": str(user.id)}, timedelta(hours=24))
    response = RedirectResponse("/dashboard", status_code=302)
    response.set_cookie("access_token", token, httponly=True, max_age=86400, samesite="lax")
    return response

@router.get("/register", response_class=HTMLResponse)
def register_page(request: Request, user=Depends(get_current_user_optional)):
    if user:
        return RedirectResponse("/dashboard", status_code=302)
    return templates.TemplateResponse(request=request, name="register.html", context={"error": None})

@router.post("/register", response_class=HTMLResponse)
def register(request: Request, name: str = Form(...), email: str = Form(...),
             password: str = Form(...), password2: str = Form(...), db: Session = Depends(get_db)):
    if password != password2:
        return templates.TemplateResponse(request=request, name="register.html", context={"error": "Senhas não coincidem"})
    if len(password) < 8:
        return templates.TemplateResponse(request=request, name="register.html", context={"error": "Senha mínima: 8 caracteres"})
    if db.query(User).filter(User.email == email.lower().strip()).first():
        return templates.TemplateResponse(request=request, name="register.html", context={"error": "E-mail já cadastrado"})
    user = User(email=email.lower().strip(), name=name, password_hash=hash_password(password))
    db.add(user)
    db.flush()
    # Criar config padrão do bot
    bot_cfg = BotConfig(user_id=user.id)
    db.add(bot_cfg)
    db.commit()
    token = create_access_token({"sub": str(user.id)}, timedelta(hours=24))
    response = RedirectResponse("/dashboard", status_code=302)
    response.set_cookie("access_token", token, httponly=True, max_age=86400, samesite="lax")
    return response

@router.get("/logout")
def logout():
    response = RedirectResponse("/login", status_code=302)
    response.delete_cookie("access_token")
    return response

@router.post("/api/auth/token")
def api_token(email: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == email.lower().strip()).first()
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=401, detail="Credenciais inválidas")
    token = create_access_token({"sub": str(user.id)})
    return {"access_token": token, "token_type": "bearer"}
