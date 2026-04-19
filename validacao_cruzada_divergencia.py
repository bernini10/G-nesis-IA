"""
FASE 3 — VALIDAÇÃO CRUZADA E ROBUSTEZ
Lei da Divergência de Fases — Variante MA50
Walk-forward, out-of-sample, generalização multi-ativo
"""
import pandas as pd
import numpy as np
import vectorbt as vbt
import warnings
warnings.filterwarnings('ignore')

print("="*70)
print("VALIDAÇÃO CRUZADA — LEI DA DIVERGÊNCIA DE FASES (MA50)")
print("="*70)

# ── Função de sinais ─────────────────────────────────────────────────────────
def gerar_sinais(df_exec, df_anc, ma_win=50):
    df_e = df_exec.copy()
    df_a = df_anc.copy()
    df_a['velocity'] = df_a['close'].pct_change()
    df_a['ma'] = df_a['close'].rolling(ma_win).mean()
    df_e['velocity'] = df_e['close'].pct_change()
    df_e['acc'] = df_e['velocity'].diff()
    anc = df_a.reindex(df_e.index, method='ffill')
    el = (anc['velocity'] > 0) & (df_e['velocity'] < 0) & (df_e['close'] > anc['ma'])
    xl = df_e['acc'] < 0
    es = (anc['velocity'] < 0) & (df_e['velocity'] > 0) & (df_e['close'] < anc['ma'])
    xs = df_e['acc'] > 0
    return el, xl, es, xs

def metricas(pf):
    s = pf.stats()
    n = int(s.get('Total Trades', 0))
    wr = float(s.get('Win Rate [%]', 0))
    ret = float(s.get('Total Return [%]', 0))
    sh = float(s.get('Sharpe Ratio', 0))
    dd = float(s.get('Max Drawdown [%]', 0))
    pf_v = float(s.get('Profit Factor', 0))
    cal = float(s.get('Calmar Ratio', 0))
    return n, wr, ret, sh, dd, pf_v, cal

# ── Dados BTC ────────────────────────────────────────────────────────────────
df_15m_full = pd.read_parquet('/root/data/ohlcv/BTC_USDT_15m.parquet')
df_1h_full  = pd.read_parquet('/root/data/ohlcv/BTC_USDT_1h.parquet')

# ── TESTE 1: Walk-Forward (janelas rolantes de 1 ano) ────────────────────────
print("\n[TESTE 1] WALK-FORWARD VALIDATION — Treino 2 anos, Teste 1 ano")
print("─"*90)
print(f"{'Período Treino':<25} {'Período Teste':<25} {'Trades':>7} {'WR%':>7} {'PF':>7} {'Sharpe':>7} {'DD%':>7} {'Ret%':>10}")
print("─"*90)

resultados_wf = []
for ano_teste in range(2022, 2026):
    ano_ini_treino = ano_teste - 2
    treino_start = f'{ano_ini_treino}-01-01'
    treino_end   = f'{ano_teste-1}-12-31'
    teste_start  = f'{ano_teste}-01-01'
    teste_end    = f'{ano_teste}-12-31'

    # Treino: verificar parâmetros funcionam
    df_e_tr = df_15m_full[treino_start:treino_end].copy()
    df_a_tr = df_1h_full[treino_start:treino_end].copy()
    el_tr, xl_tr, es_tr, xs_tr = gerar_sinais(df_e_tr, df_a_tr)
    pf_tr = vbt.Portfolio.from_signals(df_e_tr['close'], el_tr, xl_tr, es_tr, xs_tr, init_cash=10_000, fees=0.0006, freq='15T')
    n_tr, wr_tr, ret_tr, sh_tr, dd_tr, pf_tr_v, _ = metricas(pf_tr)

    # Teste: out-of-sample
    df_e_te = df_15m_full[teste_start:teste_end].copy()
    df_a_te = df_1h_full[teste_start:teste_end].copy()
    el_te, xl_te, es_te, xs_te = gerar_sinais(df_e_te, df_a_te)
    pf_te = vbt.Portfolio.from_signals(df_e_te['close'], el_te, xl_te, es_te, xs_te, init_cash=10_000, fees=0.0006, freq='15T')
    n_te, wr_te, ret_te, sh_te, dd_te, pf_te_v, _ = metricas(pf_te)

    print(f"{treino_start} → {treino_end:<16} {teste_start} → {teste_end:<16} {n_te:>7} {wr_te:>7.1f} {pf_te_v:>7.3f} {sh_te:>7.3f} {dd_te:>7.1f} {ret_te:>10.1f}")
    resultados_wf.append({'ano_teste': ano_teste, 'wr': wr_te, 'pf': pf_te_v, 'ret': ret_te, 'dd': dd_te, 'sharpe': sh_te})

wf_df = pd.DataFrame(resultados_wf)
print("─"*90)
print(f"{'MÉDIA':>50} {wf_df['wr'].mean():>7.1f} {wf_df['pf'].mean():>7.3f} {wf_df['sharpe'].mean():>7.3f} {wf_df['dd'].mean():>7.1f} {wf_df['ret'].mean():>10.1f}")
print(f"Anos lucrativos: {(wf_df['ret'] > 0).sum()}/{len(wf_df)}")

# ── TESTE 2: Out-of-Sample Puro (2024-2025) ──────────────────────────────────
print("\n[TESTE 2] OUT-OF-SAMPLE PURO — Treino: 2020-2023 | Teste: 2024-2025")
print("─"*70)

# Treino
df_e_tr = df_15m_full['2020-01-01':'2023-12-31'].copy()
df_a_tr = df_1h_full['2020-01-01':'2023-12-31'].copy()
el_tr, xl_tr, es_tr, xs_tr = gerar_sinais(df_e_tr, df_a_tr)
pf_tr = vbt.Portfolio.from_signals(df_e_tr['close'], el_tr, xl_tr, es_tr, xs_tr, init_cash=10_000, fees=0.0006, freq='15T')
n_tr, wr_tr, ret_tr, sh_tr, dd_tr, pf_tr_v, cal_tr = metricas(pf_tr)
print(f"\nTREINO (2020-2023): Trades={n_tr} | WR={wr_tr:.1f}% | PF={pf_tr_v:.3f} | Sharpe={sh_tr:.3f} | DD={dd_tr:.1f}% | Ret={ret_tr:.0f}%")

# Teste OOS
df_e_te = df_15m_full['2024-01-01':'2025-12-31'].copy()
df_a_te = df_1h_full['2024-01-01':'2025-12-31'].copy()
el_te, xl_te, es_te, xs_te = gerar_sinais(df_e_te, df_a_te)
pf_te = vbt.Portfolio.from_signals(df_e_te['close'], el_te, xl_te, es_te, xs_te, init_cash=10_000, fees=0.0006, freq='15T')
n_te, wr_te, ret_te, sh_te, dd_te, pf_te_v, cal_te = metricas(pf_te)
print(f"TESTE OOS (2024-2025): Trades={n_te} | WR={wr_te:.1f}% | PF={pf_te_v:.3f} | Sharpe={sh_te:.3f} | DD={dd_te:.1f}% | Ret={ret_te:.0f}%")
print(f"Degradação WR: {wr_tr - wr_te:.2f}pp | Degradação PF: {pf_tr_v - pf_te_v:.3f}")

# ── TESTE 3: Generalização Multi-Ativo ───────────────────────────────────────
print("\n[TESTE 3] GENERALIZAÇÃO MULTI-ATIVO (mesmos parâmetros BTC)")
print("─"*90)
print(f"{'Ativo':<12} {'Trades':>8} {'T/Dia':>7} {'WR%':>7} {'PF':>7} {'Sharpe':>8} {'DD%':>7} {'Ret%':>12}")
print("─"*90)

ativos = ['ETH', 'SOL', 'BNB', 'ADA', 'LTC', 'LINK', 'XRP', 'BCH', 'DOGE']
resultados_ativos = []

for ativo in ativos:
    try:
        exec_tf = '15m'
        anc_tf  = '1h'
        f_exec = f'/root/data/ohlcv/{ativo}_USDT_{exec_tf}.parquet'
        f_anc  = f'/root/data/ohlcv/{ativo}_USDT_{exec_tf}.parquet'  # fallback se 1h não existir

        df_e = pd.read_parquet(f'/root/data/ohlcv/{ativo}_USDT_15m.parquet')['2020-01-01':'2025-12-31'].copy()
        df_a = pd.read_parquet(f'/root/data/ohlcv/{ativo}_USDT_30m.parquet')['2020-01-01':'2025-12-31'].copy()

        el, xl, es, xs = gerar_sinais(df_e, df_a)
        pf_ativo = vbt.Portfolio.from_signals(df_e['close'], el, xl, es, xs, init_cash=10_000, fees=0.0006, freq='15T')
        n, wr, ret, sh, dd, pf_v, cal = metricas(pf_ativo)

        anos_ativo = len(df_e) * 15 / (60 * 24 * 365)
        td = n / (anos_ativo * 365) if anos_ativo > 0 else 0

        status = "✅" if td >= 1.5 and wr >= 50 and pf_v >= 1.1 else "  "
        print(f"{status} {ativo:<10} {n:>8} {td:>7.1f} {wr:>7.1f} {pf_v:>7.3f} {sh:>8.3f} {dd:>7.1f} {ret:>12.1f}")
        resultados_ativos.append({'ativo': ativo, 'trades': n, 'td': td, 'wr': wr, 'pf': pf_v, 'ret': ret, 'dd': dd})
    except Exception as e:
        print(f"  {ativo:<10} ERRO: {e}")

# ── TESTE 4: Análise por regime de mercado ───────────────────────────────────
print("\n[TESTE 4] ANÁLISE POR REGIME DE MERCADO")
print("─"*70)
regimes = {
    'Bull 2020':     ('2020-01-01', '2020-12-31'),
    'Bull 2021':     ('2021-01-01', '2021-11-10'),
    'Bear/Lateral 2022': ('2022-01-01', '2022-12-31'),
    'Lateral 2023':  ('2023-01-01', '2023-12-31'),
    'Bull 2024':     ('2024-01-01', '2024-12-31'),
    '2025':          ('2025-01-01', '2025-12-31'),
    'Crash COVID':   ('2020-02-20', '2020-03-31'),
    'Luna Crash':    ('2022-04-01', '2022-07-31'),
    'FTX Crash':     ('2022-10-01', '2022-12-31'),
    'BTC Halving':   ('2024-04-01', '2024-07-31'),
}
print(f"{'Regime':<25} {'Trades':>7} {'WR%':>7} {'PF':>7} {'Sharpe':>8} {'DD%':>7} {'Ret%':>10}")
print("─"*70)
for nome_reg, (ini, fim) in regimes.items():
    try:
        df_e_r = df_15m_full[ini:fim].copy()
        df_a_r = df_1h_full[ini:fim].copy()
        if len(df_e_r) < 200:
            continue
        el, xl, es, xs = gerar_sinais(df_e_r, df_a_r)
        pf_r = vbt.Portfolio.from_signals(df_e_r['close'], el, xl, es, xs, init_cash=10_000, fees=0.0006, freq='15T')
        n, wr, ret, sh, dd, pf_v, _ = metricas(pf_r)
        status = "✅" if wr >= 50 and pf_v >= 1.1 and ret > 0 else "❌"
        print(f"{status} {nome_reg:<23} {n:>7} {wr:>7.1f} {pf_v:>7.3f} {sh:>8.3f} {dd:>7.1f} {ret:>10.1f}")
    except Exception as e:
        print(f"  {nome_reg:<23} ERRO: {e}")

# ── RELATÓRIO FINAL ─────────────────────────────────────────────────────────
print("\n" + "="*70)
print("CONCLUSÕES DA VALIDAÇÃO CRUZADA")
print("="*70)
wf_df = pd.DataFrame(resultados_wf)
at_df = pd.DataFrame(resultados_ativos) if resultados_ativos else pd.DataFrame()

print(f"""
Walk-Forward ({len(wf_df)} anos testados out-of-sample):
  - Anos positivos: {(wf_df['ret'] > 0).sum()}/{len(wf_df)}
  - WR médio OOS  : {wf_df['wr'].mean():.1f}%
  - PF médio OOS  : {wf_df['pf'].mean():.3f}
  - Sharpe médio  : {wf_df['sharpe'].mean():.3f}
""")
if len(at_df) > 0:
    ativos_ok = at_df[at_df['wr'] >= 50]
    print(f"Generalização multi-ativo:")
    print(f"  - Ativos testados : {len(at_df)}")
    print(f"  - Ativos WR≥50%   : {len(ativos_ok)}/{len(at_df)}")
    print(f"  - WR médio geral  : {at_df['wr'].mean():.1f}%")
    print(f"  - PF médio geral  : {at_df['pf'].mean():.3f}")

print("\nValidade cruzada concluída.")
