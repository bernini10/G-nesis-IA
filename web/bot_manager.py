"""
Orquestrador de bots por usuário.
Cada usuário ativo tem um subprocesso Python independente.
"""
import os, sys, subprocess, json, signal
from pathlib import Path
from datetime import datetime
from typing import Dict

# user_id -> subprocess.Popen
_processes: Dict[int, subprocess.Popen] = {}

BOT_SCRIPT = Path(__file__).parent.parent / "bot_user.py"
LOGS_DIR   = Path(__file__).parent.parent / "logs"

def start_bot(user_id: int) -> bool:
    if user_id in _processes:
        p = _processes[user_id]
        if p.poll() is None:
            return True  # já rodando

    log_path = LOGS_DIR / f"bot_{user_id}.log"
    LOGS_DIR.mkdir(exist_ok=True)

    try:
        with open(log_path, "a") as log_file:
            proc = subprocess.Popen(
                [sys.executable, "-u", str(BOT_SCRIPT), str(user_id)],
                stdout=log_file,
                stderr=log_file,
                cwd=str(Path(__file__).parent.parent),
            )
        _processes[user_id] = proc
        return True
    except Exception as e:
        print(f"[BotManager] Erro ao iniciar bot user {user_id}: {e}")
        return False

def stop_bot(user_id: int) -> bool:
    proc = _processes.get(user_id)
    if not proc:
        return True
    try:
        proc.terminate()
        proc.wait(timeout=5)
    except:
        proc.kill()
    _processes.pop(user_id, None)
    return True

def is_running(user_id: int) -> bool:
    # Verificar processo gerenciado
    proc = _processes.get(user_id)
    if proc and proc.poll() is None:
        return True
    # Verificar processo externo via arquivo PID
    pid_file = LOGS_DIR / f"bot_{user_id}.pid"
    if pid_file.exists():
        try:
            pid = int(pid_file.read_text().strip())
            os.kill(pid, 0)  # sinal 0 apenas verifica se existe
            return True
        except (ProcessLookupError, PermissionError, ValueError):
            pass
    return False

def get_state(user_id: int) -> dict:
    state_file = LOGS_DIR / f"estado_{user_id}.json"
    if state_file.exists():
        try:
            return json.loads(state_file.read_text(encoding="utf-8"))
        except:
            pass
    return {}

def get_log_tail(user_id: int, n: int = 30) -> list:
    log_path = LOGS_DIR / f"bot_{user_id}.log"
    if not log_path.exists():
        return []
    lines = log_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    return lines[-n:]

def restart_all_from_db(db_session):
    """Chamado na inicialização do servidor para retomar bots que estavam ativos."""
    from models import BotConfig
    configs = db_session.query(BotConfig).filter(BotConfig.is_running == True).all()
    for cfg in configs:
        start_bot(cfg.user_id)
