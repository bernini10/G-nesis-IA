import os, base64
from cryptography.fernet import Fernet

_KEY = os.getenv("ENCRYPTION_KEY", "")
if not _KEY:
    # Gera uma chave estável baseada em SECRET_KEY para não perder dados
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    from cryptography.hazmat.primitives import hashes
    secret = os.getenv("SECRET_KEY", "genesis-ia-secret-change-in-production-2026").encode()
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=b"genesis_salt_v1", iterations=100_000)
    _KEY = base64.urlsafe_b64encode(kdf.derive(secret)).decode()

_fernet = Fernet(_KEY.encode() if isinstance(_KEY, str) else _KEY)

def encrypt(value: str) -> str:
    if not value:
        return ""
    return _fernet.encrypt(value.encode()).decode()

def decrypt(value: str) -> str:
    if not value:
        return ""
    try:
        return _fernet.decrypt(value.encode()).decode()
    except Exception:
        return ""
