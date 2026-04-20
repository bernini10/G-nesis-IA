"""
BOT POR USUÁRIO — Gênesis IA
Recebe user_id como argumento, lê config e credenciais do banco, opera independentemente.
Uso: python3 bot_user.py <user_id>
"""
import os, sys, time, logging, json
from datetime import datetime, timezone, timedelta
from pathlib import Path

_WEB_DIR = str(Path(__file__).resolve().parent / "web")
if _WEB_DIR not in sys.path:
    sys.path.insert(0, _WEB_DIR)

# Garante que database.py use o caminho correto independente de cwd
os.environ.setdefault("GENESIS_DB_PATH", str(Path(__file__).resolve().parent / "web" / "genesis.db"))

import numpy as np
import pandas as pd
import ccxt
from dotenv import load_dotenv

load_dotenv()

if len(sys.argv) < 2:
    print("Uso: python3 bot_user.py <user_id>")
    sys.exit(1)

USER_ID = int(sys.argv[1])
LOGS_DIR = Path(__file__).parent / "logs"
LOGS_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(LOGS_DIR / f"bot_{USER_ID}.log", encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger(f"genesis.user{USER_ID}")

# ── Carregar config do banco ──────────────────────────────────────────────────
from database import SessionLocal
from models import BotConfig, ExchangeCredential, Trade, BotState
from crypto import decrypt

db = SessionLocal()
cfg = db.query(BotConfig).filter(BotConfig.user_id == USER_ID).first()
cred = db.query(ExchangeCredential).filter(ExchangeCredential.user_id == USER_ID).first()

if not cfg or not cred:
    log.error(f"Configuração ou credenciais não encontradas para user {USER_ID}")
    sys.exit(1)

SYMBOL       = cfg.symbol
LEVERAGE     = cfg.leverage
ALOCACAO     = cfg.allocation
MA_WIN       = cfg.ma_win
TF_ANCORA    = cfg.tf_ancora
TF_EXEC      = cfg.tf_exec
DD_STOP      = cfg.dd_stop
VELAS_ANCORA = MA_WIN + 5
VELAS_EXEC   = 5

exchange = ccxt.bitget({
    "apiKey":   decrypt(cred.api_key_enc),
    "secret":   decrypt(cred.secret_enc),
    "password": decrypt(cred.passphrase_enc),
    "options":  {"defaultType": "swap"},
    "enableRateLimit": True,
})

STATE_FILE = LOGS_DIR / f"estado_{USER_ID}.json"

estado = {
    "user_id": USER_ID, "preco": 0.0, "vel_1h": 0.0, "vel_15m": 0.0,
    "acc_15m": 0.0, "ma50_1h": 0.0, "sinal": "NEUTRO",
    "posicao": "NENHUMA", "pos_lado": None, "pos_qty": 0.0,
    "pos_preco_ent": 0.0, "pos_pnl": 0.0, "saldo": 0.0,
    "saldo_inicio_dia": 0.0, "pnl_dia": 0.0, "pnl_mes": 0.0,
    "data_dia": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    "mes_atual": datetime.now(timezone.utc).strftime("%Y-%m"),
    "ultima_vela": "--", "prox_vela": "--", "ultimo_status": "Iniciando...",
    "n_trades": 0, "n_wins": 0, "bot_ativo": True, "motivo_stop": "",
}

def reload_config():
    db.refresh(cfg)
    global LEVERAGE, ALOCACAO, MA_WIN, DD_STOP
    LEVERAGE  = cfg.leverage
    ALOCACAO  = cfg.allocation
    MA_WIN    = cfg.ma_win
    DD_STOP   = cfg.dd_stop

def salvar_estado():
    try:
        dados = {**estado, "_ts_salvo": datetime.now().isoformat()}
        STATE_FILE.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
        # Atualizar BotState no banco
        bs = db.query(BotState).filter(BotState.user_id == USER_ID).order_by(BotState.ts.desc()).first()
        if not bs or (datetime.utcnow() - bs.ts).total_seconds() > 30:
            bs = BotState(user_id=USER_ID)
            db.add(bs)
        bs.ts        = datetime.utcnow()
        bs.price     = estado["preco"]
        bs.vel_1h    = estado["vel_1h"]
        bs.vel_15m   = estado["vel_15m"]
        bs.acc_15m   = estado["acc_15m"]
        bs.ma50_1h   = estado["ma50_1h"]
        bs.signal    = estado["sinal"]
        bs.position  = estado["posicao"]
        bs.pos_entry = estado["pos_preco_ent"]
        bs.pos_qty   = estado["pos_qty"]
        bs.pos_pnl   = estado["pos_pnl"]
        bs.balance   = estado["saldo"]
        bs.pnl_day   = estado["pnl_dia"]
        bs.pnl_month = estado["pnl_mes"]
        bs.n_trades  = estado["n_trades"]
        bs.n_wins    = estado["n_wins"]
        bs.status_msg= estado["ultimo_status"]
        db.commit()
    except Exception as e:
        log.error(f"Erro ao salvar estado: {e}")
        db.rollback()

def verificar_reset_diario():
    hoje = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    mes  = datetime.now(timezone.utc).strftime("%Y-%m")
    if estado["data_dia"] != hoje:
        estado["pnl_dia"] = 0.0
        estado["data_dia"] = hoje
        try:
            bal = exchange.fetch_balance({"type": "swap"})["USDT"]
            estado["saldo_inicio_dia"] = float(bal["total"])
        except: pass
    if estado["mes_atual"] != mes:
        estado["pnl_mes"] = 0.0
        estado["mes_atual"] = mes

def buscar_velas_fechadas(timeframe, n_total):
    ohlcv = exchange.fetch_ohlcv(SYMBOL, timeframe, limit=n_total + 2)
    df = pd.DataFrame(ohlcv, columns=["ts","open","high","low","close","volume"])
    df["ts"] = pd.to_datetime(df["ts"], unit="ms", utc=True)
    df = df.iloc[:-1].copy()
    if len(df) < n_total:
        raise ValueError(f"Velas insuficientes: {len(df)} < {n_total}")
    return df.tail(n_total).reset_index(drop=True)

def calcular_sinais(df_1h, df_15m):
    c1h  = df_1h["close"].values
    c15m = df_15m["close"].values
    vel_1h      = (c1h[-1]  - c1h[-2])  / c1h[-2]
    ma50_1h     = float(np.mean(c1h[-MA_WIN:]))
    vel_15m     = (c15m[-1] - c15m[-2]) / c15m[-2]
    vel_15m_ant = (c15m[-2] - c15m[-3]) / c15m[-3]
    acc_15m     = vel_15m - vel_15m_ant
    preco       = float(c15m[-1])
    return {
        "vel_1h": vel_1h, "ma50_1h": ma50_1h, "vel_15m": vel_15m,
        "acc_15m": acc_15m, "preco": preco,
        "long":       (vel_1h > 0) and (vel_15m < 0) and (preco > ma50_1h),
        "short":      (vel_1h < 0) and (vel_15m > 0) and (preco < ma50_1h),
        "saida_long": acc_15m < 0,
        "saida_short":acc_15m > 0,
    }

def obter_posicao():
    try:
        for p in exchange.fetch_positions([SYMBOL]):
            qty = float(p.get("contracts", 0) or 0)
            if qty != 0:
                lado = p.get("side", "")
                return {
                    "lado":      "LONG" if lado == "long" else "SHORT",
                    "qty":       abs(qty),
                    "preco_ent": float(p.get("entryPrice", 0) or 0),
                    "pnl":       float(p.get("unrealizedPnl", 0) or 0),
                }
    except Exception as e:
        log.error(f"Erro ao buscar posição: {e}")
    return None

def obter_saldo():
    try:
        bal = exchange.fetch_balance({"type": "swap"})["USDT"]
        estado["saldo"] = float(bal["total"])
        return float(bal["free"]), float(bal["total"])
    except: return 0.0, 0.0

def calcular_quantidade(preco):
    livre, _ = obter_saldo()
    poder = livre * ALOCACAO * LEVERAGE
    qty = float(exchange.amount_to_precision(SYMBOL, poder / preco))
    log.info(f"Capital: livre=${livre:.2f} | poder=${poder:.2f} | qty={qty}")
    return qty

def abrir_posicao(lado, preco):
    try:
        exchange.set_leverage(LEVERAGE, SYMBOL)
        qty = calcular_quantidade(preco)
        if qty <= 0: return False
        ordem = exchange.create_market_order(SYMBOL, "buy" if lado == "LONG" else "sell", qty)
        estado["n_trades"] += 1
        log.info(f"ENTRADA {lado} | qty={qty} BTC | preco≈${preco:,.2f} | orderId={ordem.get('id','?')}")
        estado["ultimo_status"] = f"ENTROU {lado} @ ${preco:,.2f}"
        return True
    except Exception as e:
        log.error(f"Erro ao abrir {lado}: {e}")
        return False

def fechar_posicao(pos, preco_saida, motivo):
    try:
        exchange.create_market_order(SYMBOL, "sell" if pos["lado"] == "LONG" else "buy", pos["qty"])
        pnl    = pos["pnl"]
        ganhou = pnl > 0
        if ganhou: estado["n_wins"] += 1
        estado["pnl_dia"]  += pnl
        estado["pnl_mes"]  += pnl
        # Salvar trade no banco
        t = Trade(
            user_id=USER_ID, ts=datetime.utcnow(), side=pos["lado"],
            entry_price=pos["preco_ent"], exit_price=preco_saida,
            qty=pos["qty"], pnl=pnl,
            result="WIN" if ganhou else "LOSS", reason=motivo,
            symbol=SYMBOL,
        )
        db.add(t)
        db.commit()
        log.info(f"SAÍDA {pos['lado']} | motivo={motivo} | PnL=${pnl:+.4f} | {'WIN' if ganhou else 'LOSS'} | PnL_dia=${estado['pnl_dia']:+.2f}")
        estado["ultimo_status"] = f"SAIU {pos['lado']} | PnL ${pnl:+.4f} ({'WIN' if ganhou else 'LOSS'})"
        return True
    except Exception as e:
        log.error(f"Erro ao fechar posição: {e}")
        db.rollback()
        return False

def segundos_para_proxima_vela():
    agora = datetime.now(timezone.utc)
    periodo = 15 * 60
    resto = (agora.minute * 60 + agora.second) % periodo
    return periodo - resto + 3

def proximo_fechamento_str():
    agora = datetime.now(timezone.utc)
    periodo = 15 * 60
    resto = (agora.minute * 60 + agora.second) % periodo
    return (agora + timedelta(seconds=(periodo - resto))).strftime("%H:%M:%S UTC")

def ciclo_principal():
    ts = datetime.now().strftime("%H:%M:%S")
    log.info(f"=== CICLO {ts} ===")
    verificar_reset_diario()
    reload_config()

    try:
        df_1h  = buscar_velas_fechadas(TF_ANCORA, VELAS_ANCORA)
        df_15m = buscar_velas_fechadas(TF_EXEC, VELAS_EXEC)
        sig    = calcular_sinais(df_1h, df_15m)
    except Exception as e:
        log.error(f"Erro ao buscar/calcular: {e}")
        return

    estado.update({
        "vel_1h": sig["vel_1h"], "vel_15m": sig["vel_15m"],
        "acc_15m": sig["acc_15m"], "ma50_1h": sig["ma50_1h"],
        "preco": sig["preco"], "ultima_vela": ts,
        "sinal": "LONG" if sig["long"] else ("SHORT" if sig["short"] else "NEUTRO"),
    })

    log.info(f"Preço=${sig['preco']:,.2f} | vel_1h={sig['vel_1h']:+.6f} | vel_15m={sig['vel_15m']:+.6f} | acc={sig['acc_15m']:+.6f} | MA50=${sig['ma50_1h']:,.2f} | Sinal={estado['sinal']}")

    # Drawdown diário
    if estado["saldo_inicio_dia"] > 0:
        dd = (estado["saldo_inicio_dia"] - estado["saldo"]) / estado["saldo_inicio_dia"]
        if dd > DD_STOP:
            log.warning(f"STOP DD diário {dd*100:.1f}%")
            estado["bot_ativo"] = False
            estado["motivo_stop"] = f"DD {dd*100:.1f}%"
            salvar_estado()
            return

    # Verificar se config mudou (stop solicitado via dashboard)
    db.refresh(cfg)
    if not cfg.is_running:
        log.info("Bot parado via dashboard")
        estado["bot_ativo"] = False
        estado["motivo_stop"] = "Parado pelo usuário"
        salvar_estado()
        sys.exit(0)

    pos = obter_posicao()
    if pos:
        estado.update({"posicao": pos["lado"], "pos_lado": pos["lado"],
                       "pos_qty": pos["qty"], "pos_preco_ent": pos["preco_ent"], "pos_pnl": pos["pnl"]})
        log.info(f"Posição: {pos['lado']} {pos['qty']} BTC @ ${pos['preco_ent']:,.2f} | PnL=${pos['pnl']:+.4f}")
        if pos["lado"] == "LONG" and sig["saida_long"]:
            fechar_posicao(pos, sig["preco"], "ACC_INVERTIDA")
        elif pos["lado"] == "SHORT" and sig["saida_short"]:
            fechar_posicao(pos, sig["preco"], "ACC_INVERTIDA")
        else:
            estado["ultimo_status"] = f"MANTENDO {pos['lado']} | PnL ${pos['pnl']:+.4f}"
    else:
        estado.update({"posicao": "NENHUMA", "pos_lado": None, "pos_pnl": 0.0})
        if sig["long"]:
            abrir_posicao("LONG", sig["preco"])
        elif sig["short"]:
            abrir_posicao("SHORT", sig["preco"])
        else:
            estado["ultimo_status"] = "AGUARDANDO SINAL"

    obter_saldo()
    salvar_estado()

def main():
    log.info(f"=== BOT USER {USER_ID} | {SYMBOL} | {LEVERAGE}x | {ALOCACAO*100:.0f}% ===")

    # Preservar valores do arquivo existente para não sobrescrever estado do monitor
    if STATE_FILE.exists():
        try:
            prev = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            for k in ('vel_1h', 'vel_15m', 'acc_15m', 'ma50_1h',
                      'ultima_vela', 'historico', 'n_trades', 'n_wins'):
                if k in prev:
                    estado[k] = prev[k]
        except Exception as _e:
            log.warning(f"Não foi possível restaurar estado anterior: {_e}")

    _, total = obter_saldo()
    if estado["saldo_inicio_dia"] == 0:
        estado["saldo_inicio_dia"] = total

    pos = obter_posicao()
    if pos:
        estado.update({"posicao": pos["lado"], "pos_lado": pos["lado"],
                       "pos_qty": pos["qty"], "pos_preco_ent": pos["preco_ent"], "pos_pnl": pos["pnl"]})
        log.info(f"POSIÇÃO DETECTADA: {pos['lado']} {pos['qty']} BTC @ ${pos['preco_ent']:,.2f}")

    Path("logs") / f"bot_{USER_ID}.pid"
    salvar_estado()

    while estado["bot_ativo"]:
        try:
            espera = segundos_para_proxima_vela()
            estado["prox_vela"] = proximo_fechamento_str()
            restantes = int(espera)
            while restantes > 0:
                estado["prox_vela"] = proximo_fechamento_str()
                try:
                    p = obter_posicao()
                    if p: estado["pos_pnl"] = p["pnl"]
                except: pass
                salvar_estado()
                time.sleep(min(10, restantes))
                restantes -= 10
            ciclo_principal()
        except KeyboardInterrupt:
            log.info("Bot encerrado")
            break
        except Exception as e:
            log.error(f"Erro no loop: {e}")
            time.sleep(15)

if __name__ == "__main__":
    main()
