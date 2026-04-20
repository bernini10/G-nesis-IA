import asyncio, json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from auth import decode_token
from database import SessionLocal
from models import User
import bot_manager

router = APIRouter()

@router.websocket("/ws/{token}")
async def websocket_endpoint(websocket: WebSocket, token: str):
    payload = decode_token(token)
    if not payload:
        await websocket.close(code=1008)
        return

    user_id = int(payload.get("sub", 0))
    db = SessionLocal()
    user = db.query(User).filter(User.id == user_id).first()
    db.close()

    if not user or not user.is_active:
        await websocket.close(code=1008)
        return

    await websocket.accept()
    try:
        while True:
            state   = bot_manager.get_state(user_id)
            running = bot_manager.is_running(user_id)
            state["bot_running"] = running
            await websocket.send_text(json.dumps(state))
            await asyncio.sleep(3)
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
