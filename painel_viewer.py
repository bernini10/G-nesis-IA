"""
PAINEL VIEWER — Gênesis IA v1.1
Lê o estado JSON e logs em tempo real. Execute em aba separada:
  python3 painel_viewer.py
"""
import json, re, time
from pathlib import Path
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.layout import Layout
from rich.live import Live
from rich import box

ESTADO_FILE = "logs/estado.json"
LOG_FILE    = "logs/divergencia_live.log"
REFRESH     = 3

console = Console()

# ─────────────────────────────────────────────────────────────────────────────
# Leitura de dados
# ─────────────────────────────────────────────────────────────────────────────

def ler_estado() -> dict:
    p = Path(ESTADO_FILE)
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except:
            pass
    return {}

def ler_erros_log(n=5) -> list:
    p = Path(LOG_FILE)
    if not p.exists():
        return []
    linhas = p.read_text(encoding="utf-8").splitlines()
    erros = []
    for ln in reversed(linhas):
        if "ERROR" in ln or "ERRO" in ln:
            ts = re.search(r"(\d{2}:\d{2}:\d{2})", ln)
            erros.append(f"[{ts.group(1) if ts else '--'}] {ln[-90:]}")
            if len(erros) >= n:
                break
    return erros

def ler_ultimos_logs(n=8) -> list:
    p = Path(LOG_FILE)
    if not p.exists():
        return []
    linhas = p.read_text(encoding="utf-8").splitlines()
    return [ln for ln in linhas[-30:] if "===" not in ln and ln.strip()][-n:]

# ─────────────────────────────────────────────────────────────────────────────
# Construção do layout
# ─────────────────────────────────────────────────────────────────────────────

def build_layout(e: dict) -> Layout:
    ts_now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # ── Física ──
    preco   = e.get("preco", 0.0)
    ma50    = e.get("ma50_1h", 0.0)
    vel_1h  = e.get("vel_1h", 0.0)
    vel_15m = e.get("vel_15m", 0.0)
    acc_15m = e.get("acc_15m", 0.0)
    sinal   = e.get("sinal", "?")
    acima   = preco > ma50

    def vc(v): return "bright_green" if v > 0 else ("bright_red" if v < 0 else "white")

    if sinal == "LONG":   sinal_txt = "[bold bright_green]▲ LONG[/]"
    elif sinal == "SHORT": sinal_txt = "[bold bright_red]▼ SHORT[/]"
    else:                  sinal_txt = "[dim]── NEUTRO ──[/]"

    fisica_txt = (
        f"  [bold]Preço BTC:[/] ${preco:>12,.2f}   "
        f"[bold]MA50(1h):[/] ${ma50:>12,.2f}   "
        f"[bold]Vs MA:[/] [{'bright_green' if acima else 'bright_red'}]{'ACIMA ▲' if acima else 'ABAIXO ▼'}[/]\n\n"
        f"  [bold]Vel 1h :[/] [{vc(vel_1h)}]{vel_1h:>+.8f}[/{vc(vel_1h)}]   "
        f"[bold]Vel 15m:[/] [{vc(vel_15m)}]{vel_15m:>+.8f}[/{vc(vel_15m)}]   "
        f"[bold]Acc 15m:[/] [{vc(acc_15m)}]{acc_15m:>+.8f}[/{vc(acc_15m)}]\n\n"
        f"  [bold]Sinal:[/] {sinal_txt}   "
        f"[bold]Última vela:[/] [cyan]{e.get('ultima_vela','--')}[/]   "
        f"[bold]Próxima:[/] [cyan]{e.get('prox_vela','--')}[/]"
    )
    p_fisica = Panel(fisica_txt, title="[bold cyan]FÍSICA — DIVERGÊNCIA DE FASES[/]", border_style="cyan")

    # ── Posição + Saldo ──
    posicao     = e.get("posicao", "NENHUMA")
    saldo       = e.get("saldo", 0.0)
    pnl_aberto  = e.get("pos_pnl", 0.0)
    pnl_dia     = e.get("pnl_dia", 0.0)
    pnl_mes     = e.get("pnl_mes", 0.0)
    n_trades    = e.get("n_trades", 0)
    n_wins      = e.get("n_wins", 0)
    wr          = n_wins / max(n_trades, 1) * 100
    bot_ativo   = e.get("bot_ativo", True)
    motivo_stop = e.get("motivo_stop", "")
    ts_salvo    = e.get("_ts_salvo", "--")

    bot_str   = "[bold bright_green]● ATIVO[/]" if bot_ativo else f"[bold red]● PARADO: {motivo_stop}[/]"
    pa_cor    = "bright_green" if pnl_aberto >= 0 else "bright_red"
    dia_cor   = "bright_green" if pnl_dia >= 0 else "bright_red"
    mes_cor   = "bright_green" if pnl_mes >= 0 else "bright_red"

    if posicao != "NENHUMA":
        qty       = e.get("pos_qty", 0.0)
        ent       = e.get("pos_preco_ent", 0.0)
        pos_cor   = "bright_green" if posicao == "LONG" else "bright_red"
        pos_txt = (
            f"  [bold]Posição :[/] [bold {pos_cor}]{posicao}[/]   "
            f"[bold]Qtd:[/] {qty:.4f} BTC   "
            f"[bold]Entrada:[/] ${ent:,.2f}   "
            f"[bold]PnL Aberto:[/] [{pa_cor}]${pnl_aberto:>+.4f} USDT[/{pa_cor}]\n"
            f"  [bold]Saldo   :[/] [bold]${saldo:,.4f} USDT[/]   "
            f"[bold]PnL Hoje:[/] [{dia_cor}]${pnl_dia:>+.4f}[/{dia_cor}]   "
            f"[bold]PnL Mês:[/] [{mes_cor}]${pnl_mes:>+.4f}[/{mes_cor}]"
        )
        border = pos_cor
    else:
        pos_txt = (
            f"  [dim]Sem posição aberta[/]\n"
            f"  [bold]Saldo:[/] [bold]${saldo:,.4f} USDT[/]   "
            f"[bold]PnL Hoje:[/] [{dia_cor}]${pnl_dia:>+.4f}[/{dia_cor}]   "
            f"[bold]PnL Mês:[/] [{mes_cor}]${pnl_mes:>+.4f}[/{mes_cor}]"
        )
        border = "dim"

    p_pos = Panel(
        pos_txt,
        title=f"[bold]POSIÇÃO / SALDO[/] | Bot: {bot_str} | Trades: {n_trades} | Wins: {n_wins} | WR: {wr:.0f}%",
        border_style=border
    )

    # ── Histórico de operações ──
    historico = e.get("historico", [])
    tab = Table(
        title=f"OPERAÇÕES FECHADAS ({len(historico)} registradas)",
        box=box.SIMPLE, expand=True, border_style="dim"
    )
    tab.add_column("Hora",      justify="center", width=10)
    tab.add_column("Data",      justify="center", width=11)
    tab.add_column("Lado",      justify="center", width=7)
    tab.add_column("Entrada",   justify="right",  width=12)
    tab.add_column("Saída",     justify="right",  width=12)
    tab.add_column("PnL",       justify="right",  width=13)
    tab.add_column("Resultado", justify="center", width=9)
    tab.add_column("Motivo",    justify="center", width=14)

    for h in historico[:15]:
        cor  = "bright_green" if h.get("resultado") == "WIN" else "bright_red"
        pnl  = h.get("pnl", 0.0)
        ent  = h.get("ent", 0.0)
        sai  = h.get("sai", 0.0)
        tab.add_row(
            h.get("ts", "--"),
            h.get("data", "--"),
            h.get("lado", "--"),
            f"${ent:,.2f}",
            f"${sai:,.2f}",
            f"[{cor}]${pnl:>+.4f}[/{cor}]",
            f"[{cor}]{h.get('resultado','--')}[/]",
            h.get("motivo", "--"),
        )

    # ── Logs recentes ──
    logs_txt = "\n".join(ler_ultimos_logs(8))
    p_logs = Panel(
        f"[dim]{logs_txt}[/]" if logs_txt else "[dim]Sem logs recentes[/]",
        title="LOGS RECENTES",
        border_style="dim"
    )

    # ── Erros ──
    erros = ler_erros_log(3)
    erros_txt = "\n".join(erros) if erros else "Nenhum erro"
    p_erros = Panel(
        f"[dim]{erros_txt}[/]",
        title="ERROS",
        border_style="red" if erros and erros[0] != "Nenhum erro" else "dim",
        height=4
    )

    # ── Status bar ──
    p_status = Panel(
        f"  [dim]Viewer: {ts_now} | Estado salvo: {ts_salvo} | Log: {LOG_FILE}[/]",
        height=3, border_style="dim"
    )

    layout = Layout()
    layout.split_column(
        Layout(p_fisica, size=9),
        Layout(p_pos,    size=6),
        Layout(tab,      ratio=1),
        Layout(p_logs,   size=10),
        Layout(p_erros,  size=4),
        Layout(p_status, size=3),
    )
    return layout

# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────

def main():
    console.print("[bold cyan]Gênesis IA — Viewer v1.1[/]")
    console.print(f"Estado: [yellow]{ESTADO_FILE}[/] | Ctrl+C para sair\n")
    e = ler_estado()
    with Live(build_layout(e), refresh_per_second=1, screen=True) as live:
        while True:
            try:
                e = ler_estado()
                live.update(build_layout(e))
                time.sleep(REFRESH)
            except KeyboardInterrupt:
                break

if __name__ == "__main__":
    main()
