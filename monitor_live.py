import os
import sys
import time
import threading
import pandas as pd
import numpy as np
from datetime import datetime
from dotenv import load_dotenv
import ccxt
from rich.console import Console
from rich.table import Table
from rich.layout import Layout
from rich.panel import Panel
from rich.live import Live
from rich.text import Text
from rich.align import Align
from rich import box

def log_erro_real(msg):
    with open("erros_projeto.log", "a") as f:
        f.write(f"{datetime.now()} - {msg}\n")

sys.path.insert(0, os.getcwd())
try:
    import physics
    from physics import pipeline_fisica
    PHYSICS_LOADED = True
except:
    PHYSICS_LOADED = False

load_dotenv()

SYMBOLS = ["BTC/USDT:USDT", "ETH/USDT:USDT"]
CONFIG_ATIVOS = {
    "BTC/USDT:USDT": {"sigma": 0.005, "tag": "BTC"},
    "ETH/USDT:USDT": {"sigma": 0.0002, "tag": "ETH"}
}

BLOQUEIO_ORDEM = {s: False for s in SYMBOLS}

exchange = ccxt.bitget({
    "apiKey": os.getenv("BITGET_API_KEY"),
    "secret": os.getenv("BITGET_API_SECRET"),
    "password": os.getenv("BITGET_PASSPHRASE"),
    "options": {"defaultType": "swap"},
})

def obter_posicao_ativa(symbol):
    try:
        pos = exchange.fetch_positions([symbol])
        for p in pos:
            if float(p.get("size", 0)) != 0:
                return p
    except: pass
    return None

def executar_ordem(symbol, lado, preco_atual):
    global BLOQUEIO_ORDEM
    try:
        if lado in ["buy", "sell"] and BLOQUEIO_ORDEM[symbol]: return "PROCESSANDO"
        
        pos_atual = obter_posicao_ativa(symbol)
        if lado in ["buy", "sell"] and pos_atual is not None:
            BLOQUEIO_ORDEM[symbol] = True
            return "POSICIONADO"

        if lado == "close":
            if pos_atual is None: 
                BLOQUEIO_ORDEM[symbol] = False
                return "AGUARDANDO"
            side_to_close = "sell" if float(pos_atual["size"]) > 0 else "buy"
            exchange.create_market_order(symbol, side_to_close, abs(float(pos_atual["size"])))
            BLOQUEIO_ORDEM[symbol] = False
            return "FECHADO"
        
        BLOQUEIO_ORDEM[symbol] = True
        exchange.set_leverage(10, symbol)
        bal = float(exchange.fetch_balance()["USDT"]["free"])
        poder_compra = (bal * 0.40 * 10)
        qty = float(exchange.amount_to_precision(symbol, poder_compra/float(preco_atual)))
        
        exchange.create_market_order(symbol, lado, qty)
        return f"IGNICAO {lado.upper()}"
    except Exception as e:
        BLOQUEIO_ORDEM[symbol] = False
        log_erro_real(f"ERRO EM {symbol}: {str(e)}")
        return "ERRO API"

class Carteira:
    def __init__(self):
        self.saldo, self.margem, self.pnl, self.update = 0.0, 0.0, 0.0, "--:--:--"

cart = Carteira()
_metricas_cache = {s: {"ok": False, "status": "AGUARDANDO"} for s in SYMBOLS}
_lock = threading.Lock()

def obter_metricas(symbol):
    try:
        ohlcv30 = exchange.fetch_ohlcv(symbol, "30m", limit=60)
        ohlcv5 = exchange.fetch_ohlcv(symbol, "5m", limit=60)
        df30 = pd.DataFrame(ohlcv30, columns=["ts","o","h","l","close","v"])
        df5 = pd.DataFrame(ohlcv5, columns=["ts","o","h","l","close","v"])
        if PHYSICS_LOADED:
            res30 = pipeline_fisica(df30)
            res5 = pipeline_fisica(df5)
            m30 = res30['close'].rolling(20).mean().iloc[-1]
            s30 = res30['close'].rolling(20).std().iloc[-1]
            v30 = float(res30["velocity"].iloc[-1])
            a5 = float(res5["velocity"].diff().iloc[-1])
            var = ((df30["close"].iloc[-1]-df30["close"].iloc[-2])/df30["close"].iloc[-2]*100)
            return {"preco": df30["close"].iloc[-1], "vel": v30, "acel": a5, "mean": m30, "std": s30, "var": var, "ok": True}
    except: pass
    return {"ok": False}

def construir_header():
    txt = f"BTC: {_metricas_cache['BTC/USDT:USDT']['status']}\nETH: {_metricas_cache['ETH/USDT:USDT']['status']}\n\nCarteira atualizada: {cart.update} | ESTRATÉGIA V6"
    return Panel(txt, border_style="bright_cyan")

def construir_painel_carteira():
    pnl_c = "bright_green" if cart.pnl >= 0 else "bright_red"
    cont = (f"  Saldo Total : ${cart.saldo:,.2f} USDT   Margem em Uso : ${cart.margem:,.2f} USDT\n"
            f"  PnL Aberto  : [{pnl_c}]{cart.pnl:+.4f} USDT[/{pnl_c}]   Drawdown Diario: 0.00%\n"
            f"  Lucro Sessão: +0.0000 USDT   Último Update : {cart.update}")
    return Panel(cont, title="CARTEIRA GÊNESIS", border_style="green")

def construir_tabela_ativos(ts):
    table = Table(title=f"PROJETO GÊNESIS | Monitor Live {ts}", box=box.SIMPLE, expand=True, border_style="cyan")
    for col in ["Ativo", "Preço Atual", "Veloc. 30m", "Acel. 5m", "Sigma", "Média 30m", "Std (0.5)", "Status"]:
        table.add_column(col, justify="center")
    with _lock:
        for s in SYMBOLS:
            m = _metricas_cache[s]
            p_val, var_val = m.get('preco',0), m.get('var',0)
            p_txt = Text.assemble((f"${p_val:,.2f} ", "bold"), (f"({var_val:+.2f}%)", "green" if var_val>=0 else "red"))
            st = m['status']
            st_style = "bold white on red" if "IGNICAO" in st else ("bold green" if st == "POSICIONADO" else "dim")
            mean_v, std_v = m.get('mean',0), m.get('std',0)*0.5
            table.add_row(CONFIG_ATIVOS[s]["tag"], p_txt, f"[{'green' if m.get('vel',0)>0 else 'red'}]{m.get('vel',0):+.8f}[/]", f"[{'green' if m.get('acel',0)>0 else 'red'}]{m.get('acel',0):+.8f}[/]", str(CONFIG_ATIVOS[s]["sigma"]), f"[{'green' if p_val > mean_v else 'red'}]${mean_v:,.2f}[/]", f"[cyan]{std_v:,.2f}[/]", f"[{st_style}]{st}[/]")
    return table

def renderizar():
    l = Layout()
    l.split_column(Layout(construir_header(), size=5), Layout(construir_painel_carteira(), size=7), Layout(construir_tabela_ativos(datetime.now().strftime("%H:%M:%S")), ratio=3), Layout(Panel("Consulte erros_projeto.log para detalhes.", title="Log de Sinais", border_style="dim"), size=5))
    return l

def worker(sym):
    while True:
        pos_info = obter_posicao_ativa(sym)
        res = obter_metricas(sym)
        if res.get("ok"):
            with _lock:
                _metricas_cache[sym].update(res)
                if pos_info: _metricas_cache[sym]["status"] = "POSICIONADO"
            sig = CONFIG_ATIVOS[sym]["sigma"]
            l_c = (res['preco'] > res['mean'] + (res['std']*0.5)) and (res['vel'] > sig) and (res['acel'] > 0)
            s_c = (res['preco'] < res['mean'] - (res['std']*0.5)) and (res['vel'] < -sig) and (res['acel'] < 0)
            if pos_info:
                if float(pos_info['size']) > 0 and res['preco'] < res['mean']: _metricas_cache[sym]["status"] = executar_ordem(sym, "close", res["preco"])
                elif float(pos_info['size']) < 0 and res['preco'] > res['mean']: _metricas_cache[sym]["status"] = executar_ordem(sym, "close", res["preco"])
            else:
                if (l_c or s_c) and not BLOQUEIO_ORDEM[sym]: _metricas_cache[sym]["status"] = executar_ordem(sym, "buy" if l_c else "sell", res["preco"])
                elif not BLOQUEIO_ORDEM[sym]: _metricas_cache[sym]["status"] = "AGUARDANDO"
        time.sleep(2)

if __name__ == "__main__":
    for s in SYMBOLS: threading.Thread(target=worker, args=(s,), daemon=True).start()
    with Live(renderizar(), refresh_per_second=1, screen=True) as live:
        while True:
            try:
                bal = exchange.fetch_balance({"type":"swap"})['USDT']
                pos = exchange.fetch_positions(SYMBOLS)
                cart.saldo, cart.margem, cart.pnl, cart.update = float(bal['total']), float(bal['used']), sum(float(p.get("unrealizedPnl", 0)) for p in pos), datetime.now().strftime("%H:%M:%S")
                live.update(renderizar())
            except: pass
            time.sleep(1)
