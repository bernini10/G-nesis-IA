"""
Script para criar o usuário admin inicial.
Uso: python3 create_admin.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from database import engine, SessionLocal
import models
from auth import hash_password
from models import User, BotConfig

models.Base.metadata.create_all(bind=engine)

db = SessionLocal()

email = input("E-mail do admin: ").strip().lower()
name  = input("Nome: ").strip()
pwd   = input("Senha (mínimo 8 chars): ").strip()

if db.query(User).filter(User.email == email).first():
    print("E-mail já cadastrado.")
    sys.exit(1)

user = User(email=email, name=name, password_hash=hash_password(pwd), is_admin=True)
db.add(user)
db.flush()
db.add(BotConfig(user_id=user.id))
db.commit()
print(f"\n✓ Admin criado com sucesso! ID: {user.id}")
print(f"  Acesse: https://severinoai.com/login")
