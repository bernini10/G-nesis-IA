from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, date, timedelta

TZ_DISPLAY = timedelta(hours=-4)   # UTC-4 Toronto — só para exibição
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from database import get_db
from models import User, Trade, BotConfig
from auth import get_current_user
import bot_manager

router = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).parent.parent / "templates"))

def get_metricas(user_id: int, db: Session, account_balance: float = None) -> dict:
    trades = db.query(Trade).filter(Trade.user_id == user_id).all()
    if not trades:
        return {"total": 0, "wins": 0, "losses": 0, "wr": 0, "pf": 0,
                "pnl_total": 0, "pnl_hoje": 0, "pnl_mes": 0,
                "max_dd_pct": 0, "max_dd_usd": 0, "maior_win": 0, "maior_loss": 0}
    total  = len(trades)
    wins   = [t for t in trades if t.result == "WIN"]
    losses = [t for t in trades if t.result == "LOSS"]
    pnl_wins   = sum(t.pnl for t in wins)
    pnl_losses = abs(sum(t.pnl for t in losses)) or 1
    hoje = date.today()
    mes  = hoje.strftime("%Y-%m")
    pnl_hoje = sum(t.pnl for t in trades if t.ts.date() == hoje)
    pnl_mes  = sum(t.pnl for t in trades if t.ts.strftime("%Y-%m") == mes)

    # Max Drawdown correto — pico-a-vale em dólares absolutos
    equity      = 0.0
    peak        = 0.0
    max_dd_usd  = 0.0
    for t in sorted(trades, key=lambda x: x.ts):
        equity += t.pnl
        if equity > peak:
            peak = equity
        dd = peak - equity          # drawdown em dólares (sempre ≥ 0)
        if dd > max_dd_usd:
            max_dd_usd = dd

    # Percentual relativo ao saldo real da conta (evita divisão por near-zero)
    if account_balance and account_balance > 0:
        max_dd_pct = round(max_dd_usd / account_balance * 100, 2)
    else:
        # Fallback: relativo ao pnl_wins acumulado (nunca divide por 0)
        max_dd_pct = round(max_dd_usd / max(pnl_wins, max_dd_usd, 0.0001) * 100, 2) if max_dd_usd > 0 else 0.0

    return {
        "total":       total,
        "wins":        len(wins),
        "losses":      len(losses),
        "wr":          round(len(wins) / total * 100, 1),
        "pf":          round(pnl_wins / pnl_losses, 2),
        "pnl_total":   round(sum(t.pnl for t in trades), 4),
        "pnl_hoje":    round(pnl_hoje, 4),
        "pnl_mes":     round(pnl_mes, 4),
        "max_dd_pct":  max_dd_pct,
        "max_dd_usd":  round(max_dd_usd, 4),
        "maior_win":   round(max((t.pnl for t in wins),   default=0), 4),
        "maior_loss":  round(min((t.pnl for t in losses), default=0), 4),
        # compat legado
        "max_dd":      max_dd_pct,
    }

@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    state   = bot_manager.get_state(user.id)
    running = bot_manager.is_running(user.id)
    cfg     = db.query(BotConfig).filter(BotConfig.user_id == user.id).first()
    balance  = float(state.get("saldo", 0) or 0)
    metricas = get_metricas(user.id, db, account_balance=balance)

    # PnL do dia/mês: estado.json é fonte primária (acumula todos os trades em tempo real)
    # DB pode estar desatualizado se o save falhou; estado nunca fica desatualizado
    if state.get("pnl_dia") is not None:
        metricas["pnl_hoje"] = round(float(state["pnl_dia"]), 4)
    if state.get("pnl_mes") is not None:
        metricas["pnl_mes"] = round(float(state["pnl_mes"]), 4)

    # Expõe flags de pausa para o template
    bot_ativo    = state.get("bot_ativo", True)
    motivo_stop  = state.get("motivo_stop", "")

    ultimos_trades = db.query(Trade).filter(Trade.user_id == user.id).order_by(Trade.ts.desc()).limit(10).all()
    return templates.TemplateResponse(request=request, name="dashboard.html", context={"user": user, "state": state,
        "running": running, "cfg": cfg, "metricas": metricas,
        "bot_ativo": bot_ativo, "motivo_stop": motivo_stop,
        "ultimos_trades": ultimos_trades, "timedelta": timedelta, "TZ_DISPLAY": TZ_DISPLAY})

@router.get("/historico", response_class=HTMLResponse)
def historico(request: Request, page: int = 1, side: str = "", result: str = "",
              user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    PAGE_SIZE = 25
    q = db.query(Trade).filter(Trade.user_id == user.id)
    if side:   q = q.filter(Trade.side == side.upper())
    if result: q = q.filter(Trade.result == result.upper())
    total  = q.count()
    trades = q.order_by(Trade.ts.desc()).offset((page-1)*PAGE_SIZE).limit(PAGE_SIZE).all()
    pages  = (total + PAGE_SIZE - 1) // PAGE_SIZE
    metricas = get_metricas(user.id, db)
    return templates.TemplateResponse(request=request, name="historico.html", context={"user": user, "trades": trades,
        "metricas": metricas, "page": page, "pages": pages,
        "total": total, "side": side, "result": result})

# ── API endpoints JSON ────────────────────────────────────────────────────────

@router.get("/api/state")
def api_state(user: User = Depends(get_current_user)):
    return bot_manager.get_state(user.id)

@router.get("/api/metricas")
def api_metricas(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    state   = bot_manager.get_state(user.id)
    balance = float(state.get("saldo", 0) or 0)
    return get_metricas(user.id, db, account_balance=balance)

@router.get("/api/log")
def api_log(user: User = Depends(get_current_user)):
    return {"lines": bot_manager.get_log_tail(user.id, 40)}

@router.get("/api/pnl_chart")
def api_pnl_chart(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    trades = db.query(Trade).filter(Trade.user_id == user.id).order_by(Trade.ts).all()
    equity = 0.0
    labels, values, colors = [], [], []
    for t in trades:
        equity += t.pnl
        labels.append((t.ts + TZ_DISPLAY).strftime("%d/%m %H:%M"))
        values.append(round(equity, 4))
        colors.append("rgba(34,197,94,0.8)" if t.pnl > 0 else "rgba(239,68,68,0.8)")
    return {"labels": labels, "values": values, "colors": colors}

@router.get("/api/daily_chart")
def api_daily_chart(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from sqlalchemy import cast, Date
    rows = (db.query(
                func.strftime("%Y-%m-%d", Trade.ts).label("dia"),
                func.sum(Trade.pnl).label("pnl"),
                func.count(Trade.id).label("n")
            )
            .filter(Trade.user_id == user.id)
            .group_by(func.strftime("%Y-%m-%d", Trade.ts))
            .order_by(func.strftime("%Y-%m-%d", Trade.ts))
            .all())
    return {
        "labels": [r.dia for r in rows],
        "pnl":    [round(r.pnl, 4) for r in rows],
        "n":      [r.n for r in rows],
        "colors": ["rgba(34,197,94,0.8)" if r.pnl >= 0 else "rgba(239,68,68,0.8)" for r in rows],
    }

@router.get("/api/exchange/balance")
def api_balance(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Consulta saldo diretamente na exchange via API do usuário."""
    from models import ExchangeCredential
    from crypto import decrypt
    import ccxt
    cred = db.query(ExchangeCredential).filter(ExchangeCredential.user_id == user.id).first()
    if not cred or not cred.api_key_enc:
        return {"error": "Credenciais não configuradas"}
    try:
        ex = ccxt.bitget({
            "apiKey":   decrypt(cred.api_key_enc),
            "secret":   decrypt(cred.secret_enc),
            "password": decrypt(cred.passphrase_enc),
            "options":  {"defaultType": "swap"},
            "enableRateLimit": True,
        })
        bal = ex.fetch_balance({"type": "swap"})
        usdt = bal.get("USDT", {})
        return {
            "total": float(usdt.get("total", 0) or 0),
            "free":  float(usdt.get("free",  0) or 0),
            "used":  float(usdt.get("used",  0) or 0),
        }
    except Exception as e:
        return {"error": str(e)}

@router.get("/api/exchange/trade_history")
def api_trade_history(
    since: str = "", until: str = "", symbol: str = "BTC/USDT:USDT",
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """Busca histórico de trades diretamente na exchange via API."""
    from models import ExchangeCredential
    from crypto import decrypt
    import ccxt
    cred = db.query(ExchangeCredential).filter(ExchangeCredential.user_id == user.id).first()
    if not cred or not cred.api_key_enc:
        return {"error": "Credenciais não configuradas"}
    try:
        ex = ccxt.bitget({
            "apiKey":   decrypt(cred.api_key_enc),
            "secret":   decrypt(cred.secret_enc),
            "password": decrypt(cred.passphrase_enc),
            "options":  {"defaultType": "swap"},
            "enableRateLimit": True,
        })
        since_ms = None
        until_ms = None
        if since:
            since_ms = int(datetime.strptime(since, "%Y-%m-%d").timestamp() * 1000)
        if until:
            until_ms = int(datetime.strptime(until, "%Y-%m-%d").timestamp() * 1000) + 86400000 - 1
        all_trades = []
        limit = 100
        from_ms = since_ms
        while True:
            batch = ex.fetch_my_trades(symbol=symbol, since=from_ms, limit=limit)
            if not batch:
                break
            filtered = batch
            if until_ms:
                filtered = [t for t in batch if t["timestamp"] <= until_ms]
            all_trades.extend(filtered)
            if len(batch) < limit:
                break
            if until_ms and batch[-1]["timestamp"] > until_ms:
                break
            from_ms = batch[-1]["timestamp"] + 1
        result = []
        for t in all_trades:
            info = t.get("info", {})
            result.append({
                "tradeId":       info.get("tradeId", t.get("id", "")),
                "orderId":       info.get("orderId", t.get("order", "")),
                "datetime":      t.get("datetime", ""),
                "symbol":        t.get("symbol", ""),
                "side":          t.get("side", ""),
                "tradeSide":     info.get("tradeSide", ""),
                "tradeScope":    info.get("tradeScope", t.get("takerOrMaker", "")),
                "takerOrMaker":  t.get("takerOrMaker", ""),
                "price":         float(t.get("price", 0) or 0),
                "amount":        float(t.get("amount", 0) or 0),
                "cost":          float(t.get("cost", 0) or 0),
                "fee":           float((t.get("fee") or {}).get("cost", 0) or 0),
                "feeCurrency":   (t.get("fee") or {}).get("currency", "USDT"),
                "profit":        float(info.get("profit", 0) or 0),
                "timestamp":     t.get("timestamp", 0),
            })
        return {"trades": result, "total": len(result)}
    except Exception as e:
        return {"error": str(e)}

@router.get("/api/exchange/ticker")
def api_ticker(symbol: str = "BTC/USDT:USDT"):
    """Preço ao vivo (endpoint público, sem autenticação)."""
    import ccxt
    try:
        ex = ccxt.bitget({"options": {"defaultType": "swap"}, "enableRateLimit": True})
        t = ex.fetch_ticker(symbol)
        return {
            "price":     float(t.get("last", 0) or 0),
            "change24h": float(t.get("percentage", 0) or 0),
            "high24h":   float(t.get("high", 0) or 0),
            "low24h":    float(t.get("low", 0) or 0),
        }
    except Exception as e:
        return {"error": str(e), "price": 0}

@router.get("/api/trades/recent")
def api_trades_recent(limit: int = 15, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Últimos trades do banco local como JSON."""
    trades = db.query(Trade).filter(Trade.user_id == user.id).order_by(Trade.ts.desc()).limit(limit).all()
    return {"trades": [
        {
            "ts":         (t.ts + TZ_DISPLAY).strftime("%d/%m %H:%M"),
            "side":       t.side,
            "entry":      float(t.entry_price),
            "exit":       float(t.exit_price),
            "qty":        float(t.qty),
            "pnl":        float(t.pnl),
            "result":     t.result,
        } for t in trades
    ]}

@router.get("/api/exchange/positions")
def api_positions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Consulta posições abertas diretamente na exchange."""
    from models import ExchangeCredential, BotConfig
    from crypto import decrypt
    import ccxt
    cred = db.query(ExchangeCredential).filter(ExchangeCredential.user_id == user.id).first()
    cfg  = db.query(BotConfig).filter(BotConfig.user_id == user.id).first()
    if not cred or not cred.api_key_enc:
        return {"error": "Credenciais não configuradas"}
    try:
        ex = ccxt.bitget({
            "apiKey":   decrypt(cred.api_key_enc),
            "secret":   decrypt(cred.secret_enc),
            "password": decrypt(cred.passphrase_enc),
            "options":  {"defaultType": "swap"},
            "enableRateLimit": True,
        })
        symbol = cfg.symbol if cfg else "BTC/USDT:USDT"
        positions = ex.fetch_positions([symbol])
        result = []
        for p in positions:
            qty = float(p.get("contracts", 0) or 0)
            if qty != 0:
                result.append({
                    "symbol":     p.get("symbol"),
                    "side":       p.get("side"),
                    "qty":        abs(qty),
                    "entry":      float(p.get("entryPrice", 0) or 0),
                    "mark":       float(p.get("markPrice", 0) or 0),
                    "pnl":        float(p.get("unrealizedPnl", 0) or 0),
                    "leverage":   p.get("leverage"),
                    "liquidation":float(p.get("liquidationPrice", 0) or 0),
                })
        return {"positions": result}
    except Exception as e:
        return {"error": str(e)}
