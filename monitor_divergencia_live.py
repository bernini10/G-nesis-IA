"""
MONITOR LIVE — LEI DA DIVERGÊNCIA DE FASES v1.1
================================================
Regras IDÊNTICAS ao backtest validado:

  LONG  : vel_1h > 0  AND  vel_15m < 0  AND  close > MA50(1h)
  SHORT : vel_1h < 0  AND  vel_15m > 0  AND  close < MA50(1h)
  EXIT  : aceleração_15m inverte sinal (acc < 0 fecha long | acc > 0 fecha short)

Sincronização: calcula APENAS no fechamento de cada vela de 15 minutos
Velas usadas : somente velas FECHADAS (a vela em formação é descartada)
Capital      : 5x alavancagem | 40% do saldo livre por trade
Exchange     : Bitget (USDT Perpetual Swap)
Ativo        : BTC/USDT:USDT
"""

import os, sys, time, logging, json
from datetime import datetime, timezone, timedelta
from pathlib import Path
import pandas as pd
import numpy as np
import ccxt
from dotenv import load_dotenv

# ── DB do web — salva trades para o dashboard ─────────────────────────────────
_WEB_DB_PATH = Path(__file__).resolve().parent / "web" / "genesis.db"
_WEB_USER_ID = 1
_WEB_SYS_PATH = str(Path(__file__).resolve().parent / "web")
if _WEB_SYS_PATH not in sys.path:
    sys.path.insert(0, _WEB_SYS_PATH)

try:
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    _db_engine = create_engine(f"sqlite:///{_WEB_DB_PATH}", connect_args={"check_same_thread": False})
    _DbSession = sessionmaker(bind=_db_engine)
    # Testa a conexão imediatamente
    _test_sess = _DbSession()
    _test_sess.execute(__import__('sqlalchemy').text("SELECT 1"))
    _test_sess.close()
    _db_ok = True
except Exception as _e:
    _db_ok = False
    print(f"[monitor] Aviso: DB web indisponível — {_e}")

# Pre-importa Trade para garantir que está disponível
_Trade = None
if _db_ok:
    try:
        from models import Trade as _Trade
    except Exception as _e:
        _db_ok = False
        print(f"[monitor] Aviso: Modelo Trade indisponível — {_e}")

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.layout import Layout
from rich.live import Live
from rich.text import Text
from rich import box

# ── Configuração ──────────────────────────────────────────────────────────────
load_dotenv()

SYMBOL       = "BTC/USDT:USDT"
LEVERAGE     = 5
ALOCACAO     = 0.40
MA_WIN       = 50
TF_ANCORA    = "1h"
TF_EXEC      = "15m"
VELAS_ANCORA = MA_WIN + 5
VELAS_EXEC   = 5
DD_STOP      = 0.05   # sobrescrito por reload_config_from_db()
ESTADO_FILE  = "logs/estado.json"

# ── Logs ──────────────────────────────────────────────────────────────────────
Path("logs").mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler("logs/divergencia_live.log", encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("genesis")

# ── Exchange ──────────────────────────────────────────────────────────────────
exchange = ccxt.bitget({
    "apiKey":   os.getenv("BITGET_API_KEY"),
    "secret":   os.getenv("BITGET_API_SECRET"),
    "password": os.getenv("BITGET_PASSPHRASE"),
    "options":  {"defaultType": "swap"},
    "enableRateLimit": True,
})

# ── Estado global ─────────────────────────────────────────────────────────────
estado = {
    "preco":            0.0,
    "vel_1h":           0.0,
    "vel_15m":          0.0,
    "acc_15m":          0.0,
    "ma50_1h":          0.0,
    "sinal":            "NEUTRO",
    "posicao":          "NENHUMA",
    "pos_lado":         None,
    "pos_qty":          0.0,
    "pos_preco_ent":    0.0,
    "pos_pnl":          0.0,
    "saldo":            0.0,
    "saldo_inicio_dia": 0.0,
    "pnl_dia":          0.0,
    "pnl_mes":          0.0,
    "data_dia":         datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    "mes_atual":        datetime.now(timezone.utc).strftime("%Y-%m"),
    "ultima_vela":      "--",
    "prox_vela":        "--",
    "ultimo_status":    "Iniciando...",
    "historico":        [],
    "n_trades":         0,
    "n_wins":           0,
    "bot_ativo":        True,
    "motivo_stop":      "",
}

# ─────────────────────────────────────────────────────────────────────────────
# PERSISTÊNCIA DE ESTADO
# ─────────────────────────────────────────────────────────────────────────────

def reload_config_from_db():
    """Lê DD_STOP e demais configs do banco — garante que mudanças no site surtam efeito."""
    global DD_STOP, LEVERAGE, ALOCACAO
    if not _db_ok:
        return
    try:
        from models import BotConfig
        sess = _DbSession()
        cfg = sess.query(BotConfig).filter(BotConfig.user_id == _WEB_USER_ID).first()
        if cfg:
            DD_STOP  = float(cfg.dd_stop)
            LEVERAGE = int(cfg.leverage)
            ALOCACAO = float(cfg.allocation)
        sess.close()
    except Exception as e:
        log.warning(f"[DB] reload_config falhou: {e}")

def salvar_estado():
    try:
        dados = {k: v for k, v in estado.items()}
        dados["_ts_salvo"] = datetime.now().isoformat()
        Path(ESTADO_FILE).write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as e:
        log.error(f"Erro ao salvar estado: {e}")

def carregar_estado():
    """Restaura historico, contadores e PnL acumulado de execuções anteriores."""
    p = Path(ESTADO_FILE)
    if not p.exists():
        return
    try:
        dados = json.loads(p.read_text(encoding="utf-8"))
        hoje = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        mes  = datetime.now(timezone.utc).strftime("%Y-%m")

        estado["historico"] = dados.get("historico", [])
        estado["n_trades"]  = dados.get("n_trades", 0)
        estado["n_wins"]    = dados.get("n_wins", 0)

        # Restaura PnL do dia apenas se for o mesmo dia
        if dados.get("data_dia") == hoje:
            estado["pnl_dia"] = dados.get("pnl_dia", 0.0)
            estado["saldo_inicio_dia"] = dados.get("saldo_inicio_dia", 0.0)
        else:
            estado["pnl_dia"] = 0.0

        # Restaura PnL do mês apenas se for o mesmo mês
        if dados.get("mes_atual") == mes:
            estado["pnl_mes"] = dados.get("pnl_mes", 0.0)
        else:
            estado["pnl_mes"] = 0.0

        estado["data_dia"]  = hoje
        estado["mes_atual"] = mes
        log.info(f"Estado restaurado: {estado['n_trades']} trades | PnL dia=${estado['pnl_dia']:+.2f} | PnL mês=${estado['pnl_mes']:+.2f}")
    except Exception as e:
        log.error(f"Erro ao carregar estado: {e}")

# ─────────────────────────────────────────────────────────────────────────────
# FUNÇÕES DE FÍSICA
# ─────────────────────────────────────────────────────────────────────────────

def calcular_sinais(df_1h: pd.DataFrame, df_15m: pd.DataFrame) -> dict:
    close_1h  = df_1h["close"].values
    close_15m = df_15m["close"].values

    vel_1h      = (close_1h[-1]  - close_1h[-2])  / close_1h[-2]
    ma50_1h     = float(np.mean(close_1h[-MA_WIN:]))
    vel_15m     = (close_15m[-1] - close_15m[-2]) / close_15m[-2]
    vel_15m_ant = (close_15m[-2] - close_15m[-3]) / close_15m[-3]
    acc_15m     = vel_15m - vel_15m_ant
    preco_atual = float(close_15m[-1])

    return {
        "vel_1h":     vel_1h,
        "ma50_1h":    ma50_1h,
        "vel_15m":    vel_15m,
        "acc_15m":    acc_15m,
        "preco":      preco_atual,
        "long":       (vel_1h > 0) and (vel_15m < 0) and (preco_atual > ma50_1h),
        "short":      (vel_1h < 0) and (vel_15m > 0) and (preco_atual < ma50_1h),
        "saida_long": acc_15m < 0,
        "saida_short":acc_15m > 0,
    }

# ─────────────────────────────────────────────────────────────────────────────
# FUNÇÕES DE DADOS
# ─────────────────────────────────────────────────────────────────────────────

def buscar_velas_fechadas(timeframe: str, n_total: int) -> pd.DataFrame:
    ohlcv = exchange.fetch_ohlcv(SYMBOL, timeframe, limit=n_total + 2)
    df = pd.DataFrame(ohlcv, columns=["ts", "open", "high", "low", "close", "volume"])
    df["ts"] = pd.to_datetime(df["ts"], unit="ms", utc=True)
    df = df.iloc[:-1].copy()
    if len(df) < n_total:
        raise ValueError(f"Velas insuficientes: {len(df)} < {n_total}")
    return df.tail(n_total).reset_index(drop=True)

# ─────────────────────────────────────────────────────────────────────────────
# FUNÇÕES DE EXECUÇÃO
# ─────────────────────────────────────────────────────────────────────────────

def obter_posicao():
    try:
        posicoes = exchange.fetch_positions([SYMBOL])
        for p in posicoes:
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
    except Exception as e:
        log.error(f"Erro ao buscar saldo: {e}")
        return 0.0, 0.0

def calcular_quantidade(preco: float) -> float:
    try:
        livre, total = obter_saldo()
        poder = livre * ALOCACAO * LEVERAGE
        qty = poder / preco
        qty = float(exchange.amount_to_precision(SYMBOL, qty))
        log.info(f"Capital: livre=${livre:.2f} | alocado=${livre*ALOCACAO:.2f} | 5x=${poder:.2f} | qty={qty} BTC")
        return qty
    except Exception as e:
        log.error(f"Erro ao calcular quantidade: {e}")
        return 0.0

def verificar_reset_diario():
    hoje = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    mes  = datetime.now(timezone.utc).strftime("%Y-%m")
    if estado["data_dia"] != hoje:
        log.info(f"Novo dia — resetando PnL do dia. Anterior: ${estado['pnl_dia']:+.2f}")
        _, total = obter_saldo()
        estado["pnl_dia"]          = 0.0
        estado["data_dia"]         = hoje
        estado["saldo_inicio_dia"] = total
    if estado["mes_atual"] != mes:
        log.info(f"Novo mês — resetando PnL do mês. Anterior: ${estado['pnl_mes']:+.2f}")
        estado["pnl_mes"]   = 0.0
        estado["mes_atual"] = mes

def abrir_posicao(lado: str, preco: float):
    try:
        exchange.set_leverage(LEVERAGE, SYMBOL)
        qty = calcular_quantidade(preco)
        if qty <= 0:
            log.error("Quantidade inválida — ordem cancelada")
            return False
        side_ccxt = "buy" if lado == "LONG" else "sell"
        ordem = exchange.create_market_order(SYMBOL, side_ccxt, qty)
        estado["n_trades"] += 1
        log.info(f"ENTRADA {lado} | qty={qty} BTC | preco≈${preco:,.2f} | orderId={ordem.get('id','?')}")
        estado["ultimo_status"] = f"ENTROU {lado} @ ${preco:,.2f}"
        return True
    except Exception as e:
        log.error(f"Erro ao abrir posição {lado}: {e}")
        estado["ultimo_status"] = f"ERRO ENTRADA: {e}"
        return False

def _salvar_trade_no_db(pos, preco_saida, pnl, ganhou, motivo):
    """Persiste trade fechado no DB do web dashboard."""
    if not _db_ok or _Trade is None:
        log.warning(f"[DB] Trade NÃO salvo (db_ok={_db_ok}, Trade={_Trade is not None}): {pos['lado']} PnL=${pnl:+.4f}")
        return
    for tentativa in range(3):
        sess = None
        try:
            sess = _DbSession()
            t = _Trade(
                user_id    = _WEB_USER_ID,
                ts         = datetime.utcnow(),
                side       = pos["lado"],
                entry_price= float(pos["preco_ent"]),
                exit_price = float(preco_saida),
                qty        = float(pos.get("qty", 0)),
                pnl        = float(pnl),
                result     = "WIN" if ganhou else "LOSS",
                reason     = motivo,
                symbol     = SYMBOL,
            )
            sess.add(t)
            sess.commit()
            log.info(f"[DB] Trade salvo: {pos['lado']} PnL=${pnl:+.4f}")
            return
        except Exception as e:
            log.error(f"[DB] Erro tentativa {tentativa+1}/3: {e}")
            if sess:
                try: sess.rollback()
                except: pass
        finally:
            if sess:
                try: sess.close()
                except: pass

def fechar_posicao(pos: dict, preco_saida: float, motivo: str):
    try:
        side_ccxt = "sell" if pos["lado"] == "LONG" else "buy"
        ordem = exchange.create_market_order(SYMBOL, side_ccxt, pos["qty"])

        pnl    = pos["pnl"]
        ganhou = pnl > 0
        if ganhou:
            estado["n_wins"] += 1

        # Acumular PnL do dia e mês
        estado["pnl_dia"] += pnl
        estado["pnl_mes"] += pnl

        registro = {
            "ts":       datetime.now().strftime("%H:%M:%S"),
            "data":     datetime.now().strftime("%Y-%m-%d"),
            "lado":     pos["lado"],
            "ent":      pos["preco_ent"],
            "sai":      preco_saida,
            "pnl":      pnl,
            "motivo":   motivo,
            "resultado":"WIN" if ganhou else "LOSS",
        }
        estado["historico"].insert(0, registro)
        estado["historico"] = estado["historico"][:50]  # mantém últimos 50

        # ── Persistir no DB do dashboard ─────────────────────────────────
        _salvar_trade_no_db(pos, preco_saida, pnl, ganhou, motivo)

        log.info(f"SAÍDA {pos['lado']} | motivo={motivo} | PnL=${pnl:+.4f} | {'WIN' if ganhou else 'LOSS'} | PnL_dia=${estado['pnl_dia']:+.2f}")
        estado["ultimo_status"] = f"SAIU {pos['lado']} | PnL ${pnl:+.4f} ({'WIN' if ganhou else 'LOSS'})"
        return True
    except Exception as e:
        log.error(f"Erro ao fechar posição: {e}")
        estado["ultimo_status"] = f"ERRO SAÍDA: {e}"
        return False

# ─────────────────────────────────────────────────────────────────────────────
# SINCRONIZAÇÃO
# ─────────────────────────────────────────────────────────────────────────────

def segundos_para_proxima_vela_15m() -> float:
    agora = datetime.now(timezone.utc)
    segundos_totais = agora.minute * 60 + agora.second
    periodo = 15 * 60
    resto = segundos_totais % periodo
    return periodo - resto + 3

def proximo_fechamento_str() -> str:
    agora = datetime.now(timezone.utc)
    segundos_totais = agora.minute * 60 + agora.second
    periodo = 15 * 60
    resto = segundos_totais % periodo
    proxima = agora + timedelta(seconds=(periodo - resto))
    return proxima.strftime("%H:%M:%S UTC")

# ─────────────────────────────────────────────────────────────────────────────
# CICLO PRINCIPAL
# ─────────────────────────────────────────────────────────────────────────────

def ciclo_principal():
    ts_ciclo = datetime.now().strftime("%H:%M:%S")
    log.info(f"=== CICLO {ts_ciclo} ===")

    reload_config_from_db()
    verificar_reset_diario()

    try:
        df_1h  = buscar_velas_fechadas(TF_ANCORA, VELAS_ANCORA)
        df_15m = buscar_velas_fechadas(TF_EXEC, VELAS_EXEC)
    except Exception as e:
        log.error(f"Erro ao buscar velas: {e}")
        return

    try:
        sig = calcular_sinais(df_1h, df_15m)
    except Exception as e:
        log.error(f"Erro ao calcular sinais: {e}")
        return

    estado["vel_1h"]    = sig["vel_1h"]
    estado["vel_15m"]   = sig["vel_15m"]
    estado["acc_15m"]   = sig["acc_15m"]
    estado["ma50_1h"]   = sig["ma50_1h"]
    estado["preco"]     = sig["preco"]
    estado["ultima_vela"] = ts_ciclo

    sinal_str = "LONG" if sig["long"] else ("SHORT" if sig["short"] else "NEUTRO")
    estado["sinal"] = sinal_str

    log.info(
        f"Preço=${sig['preco']:,.2f} | vel_1h={sig['vel_1h']:+.6f} | "
        f"vel_15m={sig['vel_15m']:+.6f} | acc_15m={sig['acc_15m']:+.6f} | "
        f"MA50_1h=${sig['ma50_1h']:,.2f} | Sinal={sinal_str}"
    )

    # Drawdown diário
    if estado["saldo_inicio_dia"] > 0:
        dd_hoje = (estado["saldo_inicio_dia"] - estado["saldo"]) / estado["saldo_inicio_dia"]
        if dd_hoje > DD_STOP:
            log.warning(f"STOP: drawdown diário {dd_hoje*100:.1f}% > {DD_STOP*100:.0f}% — bot pausado")
            estado["bot_ativo"]    = False
            estado["motivo_stop"]  = f"DD diário {dd_hoje*100:.1f}%"
            salvar_estado()
            return

    # Verificar posição
    pos = obter_posicao()
    if pos:
        estado["posicao"]       = pos["lado"]
        estado["pos_lado"]      = pos["lado"]
        estado["pos_qty"]       = pos["qty"]
        estado["pos_preco_ent"] = pos["preco_ent"]
        estado["pos_pnl"]       = pos["pnl"]
        log.info(f"Posição aberta: {pos['lado']} {pos['qty']} BTC @ ${pos['preco_ent']:,.2f} | PnL=${pos['pnl']:+.4f}")
    else:
        estado["posicao"]  = "NENHUMA"
        estado["pos_lado"] = None
        estado["pos_pnl"]  = 0.0

    if not estado["bot_ativo"]:
        log.warning(f"Bot pausado: {estado['motivo_stop']}")
        salvar_estado()
        return

    # Decisão
    if pos:
        if pos["lado"] == "LONG" and sig["saida_long"]:
            log.info(f"SINAL DE SAÍDA LONG | acc_15m={sig['acc_15m']:+.6f} < 0")
            fechar_posicao(pos, sig["preco"], "ACC_INVERTIDA")
        elif pos["lado"] == "SHORT" and sig["saida_short"]:
            log.info(f"SINAL DE SAÍDA SHORT | acc_15m={sig['acc_15m']:+.6f} > 0")
            fechar_posicao(pos, sig["preco"], "ACC_INVERTIDA")
        else:
            log.info(f"Posição {pos['lado']} mantida | sem sinal de saída")
            estado["ultimo_status"] = f"MANTENDO {pos['lado']} | PnL ${pos['pnl']:+.4f}"
    else:
        if sig["long"]:
            log.info(f"SINAL LONG | vel_1h={sig['vel_1h']:+.6f}>0 | vel_15m={sig['vel_15m']:+.6f}<0 | close>{sig['ma50_1h']:,.2f}")
            abrir_posicao("LONG", sig["preco"])
        elif sig["short"]:
            log.info(f"SINAL SHORT | vel_1h={sig['vel_1h']:+.6f}<0 | vel_15m={sig['vel_15m']:+.6f}>0 | close<{sig['ma50_1h']:,.2f}")
            abrir_posicao("SHORT", sig["preco"])
        else:
            log.info("Sem sinal — aguardando próxima vela")
            estado["ultimo_status"] = "AGUARDANDO SINAL"

    # Atualizar saldo e salvar estado
    obter_saldo()
    salvar_estado()

# ─────────────────────────────────────────────────────────────────────────────
# DASHBOARD RICH
# ─────────────────────────────────────────────────────────────────────────────

console = Console()

def cor_valor(v, positivo_e_bom=True):
    if v > 0:
        return "bright_green" if positivo_e_bom else "bright_red"
    elif v < 0:
        return "bright_red" if positivo_e_bom else "bright_green"
    return "white"

def construir_dashboard() -> Layout:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    bot_status = "[bold bright_green]● ATIVO[/]" if estado["bot_ativo"] else f"[bold red]● PARADO: {estado['motivo_stop']}[/]"

    # ── Física ──
    v1h_cor  = cor_valor(estado["vel_1h"])
    v15m_cor = cor_valor(estado["vel_15m"])
    acc_cor  = cor_valor(estado["acc_15m"])
    preco    = estado["preco"]
    ma50     = estado["ma50_1h"]
    acima_ma = preco > ma50

    fisica_txt = (
        f"  [bold]Preço BTC  :[/] ${preco:>12,.2f}   "
        f"[bold]MA50(1h):[/] ${ma50:>12,.2f}   "
        f"[bold]Vs MA:[/] [{'bright_green' if acima_ma else 'bright_red'}]{'ACIMA ▲' if acima_ma else 'ABAIXO ▼'}[/]\n\n"
        f"  [bold]Vel 1h     :[/] [{v1h_cor}]{estado['vel_1h']:>+.8f}[/{v1h_cor}]   "
        f"[bold]Vel 15m:[/] [{v15m_cor}]{estado['vel_15m']:>+.8f}[/{v15m_cor}]   "
        f"[bold]Acc 15m:[/] [{acc_cor}]{estado['acc_15m']:>+.8f}[/{acc_cor}]\n\n"
        f"  [bold]Sinal      :[/] "
    )
    sinal = estado["sinal"]
    if sinal == "LONG":   fisica_txt += "[bold bright_green]▲ LONG[/]"
    elif sinal == "SHORT": fisica_txt += "[bold bright_red]▼ SHORT[/]"
    else:                  fisica_txt += "[dim]── NEUTRO ──[/]"
    fisica_txt += (
        f"   [bold]Última vela:[/] [cyan]{estado['ultima_vela']}[/]"
        f"   [bold]Próxima:[/] [cyan]{estado['prox_vela']}[/]"
    )
    painel_fisica = Panel(fisica_txt, title="[bold cyan]FÍSICA — LEI DA DIVERGÊNCIA DE FASES[/]", border_style="cyan")

    # ── Posição + Saldo ──
    pos = estado["posicao"]
    pnl_dia_cor = "bright_green" if estado["pnl_dia"] >= 0 else "bright_red"
    pnl_mes_cor = "bright_green" if estado["pnl_mes"] >= 0 else "bright_red"

    if pos != "NENHUMA":
        pnl     = estado["pos_pnl"]
        pnl_cor = "bright_green" if pnl >= 0 else "bright_red"
        pos_txt = (
            f"  [bold]Posição :[/] [bold {'bright_green' if pos=='LONG' else 'bright_red'}]{pos}[/]   "
            f"[bold]Qtd:[/] {estado['pos_qty']:.4f} BTC   "
            f"[bold]Entrada:[/] ${estado['pos_preco_ent']:,.2f}   "
            f"[bold]PnL Aberto:[/] [{pnl_cor}]${pnl:>+.4f}[/{pnl_cor}]\n"
            f"  [bold]Saldo   :[/] ${estado['saldo']:,.2f} USDT   "
            f"[bold]PnL Hoje:[/] [{pnl_dia_cor}]${estado['pnl_dia']:>+.4f}[/{pnl_dia_cor}]   "
            f"[bold]PnL Mês:[/] [{pnl_mes_cor}]${estado['pnl_mes']:>+.4f}[/{pnl_mes_cor}]"
        )
        border = "bright_green" if pos == "LONG" else "bright_red"
    else:
        pos_txt = (
            f"  [dim]Sem posição aberta[/]   "
            f"[bold]Saldo:[/] ${estado['saldo']:,.2f} USDT   "
            f"[bold]PnL Hoje:[/] [{pnl_dia_cor}]${estado['pnl_dia']:>+.4f}[/{pnl_dia_cor}]   "
            f"[bold]PnL Mês:[/] [{pnl_mes_cor}]${estado['pnl_mes']:>+.4f}[/{pnl_mes_cor}]"
        )
        border = "dim"

    wr = estado["n_wins"] / max(estado["n_trades"], 1) * 100
    painel_pos = Panel(
        pos_txt,
        title=f"[bold]POSIÇÃO / SALDO[/] | Bot: {bot_status} | Trades: {estado['n_trades']} | WR: {wr:.0f}%",
        border_style=border
    )

    # ── Histórico ──
    tabela = Table(
        title="OPERAÇÕES FECHADAS",
        box=box.SIMPLE, expand=True, border_style="dim"
    )
    tabela.add_column("Hora",      justify="center", width=10)
    tabela.add_column("Data",      justify="center", width=11)
    tabela.add_column("Lado",      justify="center", width=7)
    tabela.add_column("Entrada",   justify="right",  width=12)
    tabela.add_column("Saída",     justify="right",  width=12)
    tabela.add_column("PnL",       justify="right",  width=12)
    tabela.add_column("Resultado", justify="center", width=8)
    tabela.add_column("Motivo",    justify="center", width=14)

    for h in estado["historico"][:15]:
        cor = "bright_green" if h["resultado"] == "WIN" else "bright_red"
        tabela.add_row(
            h["ts"],
            h.get("data", "--"),
            h["lado"],
            f"${h['ent']:,.2f}",
            f"${h['sai']:,.2f}",
            f"[{cor}]${h['pnl']:+.4f}[/{cor}]",
            f"[{cor}]{h['resultado']}[/]",
            h["motivo"],
        )

    painel_status = Panel(
        f"  {ts} | {estado['ultimo_status']}",
        title="LOG", border_style="dim", height=3
    )

    layout = Layout()
    layout.split_column(
        Layout(painel_fisica, size=8),
        Layout(painel_pos,    size=5),
        Layout(tabela,        ratio=1),
        Layout(painel_status, size=3),
    )
    return layout

# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────

def main():
    log.info("=" * 60)
    log.info("GENESIS IA — LEI DA DIVERGÊNCIA DE FASES v1.1")
    log.info(f"Ativo: {SYMBOL} | Leverage: {LEVERAGE}x | Alocação: {ALOCACAO*100:.0f}%")
    log.info(f"Lógica: 1h/15m | MA{MA_WIN} | Saída: inversão de aceleração")
    log.info("=" * 60)

    # Restaurar histórico e PnL acumulado
    carregar_estado()

    # Carregar saldo inicial
    try:
        livre, total = obter_saldo()
        if estado["saldo_inicio_dia"] == 0.0:
            estado["saldo_inicio_dia"] = total
        log.info(f"Saldo atual: ${total:,.2f} USDT (livre: ${livre:,.2f})")
    except Exception as e:
        log.error(f"Erro ao carregar saldo: {e}")
        sys.exit(1)

    # Verificar posição aberta existente
    pos_existente = obter_posicao()
    if pos_existente:
        estado["posicao"]       = pos_existente["lado"]
        estado["pos_lado"]      = pos_existente["lado"]
        estado["pos_qty"]       = pos_existente["qty"]
        estado["pos_preco_ent"] = pos_existente["preco_ent"]
        estado["pos_pnl"]       = pos_existente["pnl"]
        log.info(
            f"POSIÇÃO EXISTENTE DETECTADA: {pos_existente['lado']} "
            f"{pos_existente['qty']} BTC @ ${pos_existente['preco_ent']:,.2f} | "
            f"PnL=${pos_existente['pnl']:+.4f}"
        )
    else:
        log.info("Sem posição aberta — aguardando sinal")

    log.info("Aguardando próxima vela de 15m...")

    # Salvar estado inicial
    Path("logs/divergencia.pid").write_text(str(os.getpid()))
    salvar_estado()

    with Live(construir_dashboard(), refresh_per_second=1, screen=True) as live:
        while True:
            try:
                espera = segundos_para_proxima_vela_15m()
                estado["prox_vela"] = proximo_fechamento_str()

                segundos_restantes = int(espera)
                while segundos_restantes > 0:
                    estado["prox_vela"] = proximo_fechamento_str()
                    try:
                        pos = obter_posicao()
                        if pos:
                            estado["pos_pnl"] = pos["pnl"]
                            estado["posicao"] = pos["lado"]
                        else:
                            if estado["posicao"] != "NENHUMA":
                                estado["posicao"] = "NENHUMA"
                                estado["pos_pnl"] = 0.0
                    except:
                        pass
                    live.update(construir_dashboard())
                    time.sleep(min(5, segundos_restantes))
                    segundos_restantes -= 5

                ciclo_principal()
                live.update(construir_dashboard())

            except KeyboardInterrupt:
                log.info("Bot encerrado pelo usuário (Ctrl+C)")
                salvar_estado()
                break
            except Exception as e:
                log.error(f"Erro no loop principal: {e}")
                time.sleep(10)

if __name__ == "__main__":
    main()
