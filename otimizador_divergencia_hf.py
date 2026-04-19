"""
OTIMIZADOR FINO — LEI DA DIVERGÊNCIA DE FASES
Objetivo: Refinar parâmetros e adicionar filtros físicos à estratégia base
"""
import pandas as pd
import numpy as np
import vectorbt as vbt
import warnings
warnings.filterwarnings('ignore')

print("="*70)
print("OTIMIZADOR FINO — DIVERGÊNCIA DE FASES 1h/15m")
print("="*70)

# ── Dados ───────────────────────────────────────────────────────────────────
df_15m = pd.read_parquet('/root/data/ohlcv/BTC_USDT_15m.parquet')['2020-01-01':'2025-12-31'].copy()
df_1h  = pd.read_parquet('/root/data/ohlcv/BTC_USDT_1h.parquet')['2020-01-01':'2025-12-31'].copy()

ANOS = 6.0
RESULTADOS = []

def backtest(nome, df_exec, el, xl, es, xs):
    try:
        pf = vbt.Portfolio.from_signals(
            close=df_exec['close'],
            entries=el, exits=xl,
            short_entries=es, short_exits=xs,
            init_cash=10_000, fees=0.0006, freq='15T'
        )
        s = pf.stats()
        n = int(s.get('Total Trades', 0))
        if n < 100:
            return None
        wr  = float(s.get('Win Rate [%]', 0))
        ret = float(s.get('Total Return [%]', 0))
        sh  = float(s.get('Sharpe Ratio', 0))
        dd  = float(s.get('Max Drawdown [%]', 0))
        pf_  = float(s.get('Profit Factor', 0))
        cal = float(s.get('Calmar Ratio', 0))
        td  = n / (ANOS * 365)
        r = dict(nome=nome, trades=n, trades_dia=round(td,2), wr=round(wr,2),
                 pf=round(pf_,3), ret=round(ret,1), sharpe=round(sh,3),
                 dd=round(dd,2), calmar=round(cal,3))
        RESULTADOS.append(r)
        ok = "✅" if td >= 2 and wr >= 50 and pf_ >= 1.1 else "  "
        print(f"  {ok} {nome:<65} | T:{n:>5} | {td:.1f}/d | WR:{wr:>5.1f}% | PF:{pf_:>6.3f} | Ret:{ret:>10.0f}% | DD:{dd:>5.1f}% | Cal:{cal:>7.2f}")
        return r
    except Exception as e:
        return None

# ── Física base pré-calculada ────────────────────────────────────────────────
df_1h['velocity']  = df_1h['close'].pct_change()
df_1h['acc']       = df_1h['velocity'].diff()

df_15m['velocity'] = df_15m['close'].pct_change()
df_15m['acc']      = df_15m['velocity'].diff()
df_15m['jerk']     = df_15m['acc'].diff()
df_15m['vol_z']    = (df_15m['volume'] - df_15m['volume'].rolling(20).mean()) / (df_15m['volume'].rolling(20).std() + 1e-10)
df_15m['vwap']     = (df_15m['close'] * df_15m['volume']).rolling(20).sum() / df_15m['volume'].rolling(20).sum()

# RSI
delta = df_15m['close'].diff()
ganho = delta.clip(lower=0).rolling(14).mean()
perda = (-delta.clip(upper=0)).rolling(14).mean()
df_15m['rsi'] = 100 - 100/(1+ganho/(perda+1e-10))

# Temperatura (volatilidade)
df_15m['temp'] = df_15m['velocity'].rolling(20).std()
df_15m['temp_ma'] = df_15m['temp'].rolling(50).mean()

# Reynolds (turbulência)
df_15m['visc'] = (df_15m['high'] - df_15m['low']) / df_15m['close']
df_15m['visc_ma'] = df_15m['visc'].rolling(20).mean()
df_15m['reynolds'] = df_15m['velocity'].abs() / (df_15m['visc_ma'] + 1e-10)
df_15m['reynolds_ma'] = df_15m['reynolds'].rolling(30).mean()

# ATR
df_15m['tr'] = np.maximum(df_15m['high']-df_15m['low'],
               np.maximum(abs(df_15m['high']-df_15m['close'].shift(1)),
                          abs(df_15m['low']-df_15m['close'].shift(1))))
df_15m['atr'] = df_15m['tr'].rolling(14).mean()
df_15m['atr_norm'] = df_15m['atr'] / df_15m['close']
df_15m['atr_ma'] = df_15m['atr_norm'].rolling(50).mean()

# ── Fase 2A: Grid Search de Janela MA da Âncora ─────────────────────────────
print("\n[2A] GRID SEARCH — JANELA DA MA NA ÂNCORA (1h)")
print("─"*120)
for ma_win in [10, 14, 20, 30, 50]:
    df_1h[f'ma{ma_win}'] = df_1h['close'].rolling(ma_win).mean()
    anc = df_1h.reindex(df_15m.index, method='ffill')
    for acc_exit in [True, False]:
        nome = f"Div_MA{ma_win}_AccExit{'T' if acc_exit else 'F'}"
        el = (anc['velocity'] > 0) & (df_15m['velocity'] < 0) & (df_15m['close'] > anc[f'ma{ma_win}'])
        es = (anc['velocity'] < 0) & (df_15m['velocity'] > 0) & (df_15m['close'] < anc[f'ma{ma_win}'])
        if acc_exit:
            xl = df_15m['acc'] < 0
            xs = df_15m['acc'] > 0
        else:
            xl = df_15m['velocity'] > 0  # Sai quando velocidade vira positiva
            xs = df_15m['velocity'] < 0
        backtest(nome, df_15m, el, xl, es, xs)

# ── Fase 2B: Filtros de Temperatura (Termodinâmica) ─────────────────────────
print("\n[2B] FILTROS TERMODINÂMICOS — TEMPERATURA DO MERCADO")
print("─"*120)
anc = df_1h.reindex(df_15m.index, method='ffill')
anc['ma20'] = df_1h['close'].rolling(20).mean().reindex(df_15m.index, method='ffill')
el_base = (anc['velocity'] > 0) & (df_15m['velocity'] < 0) & (df_15m['close'] > anc['ma20'])
es_base = (anc['velocity'] < 0) & (df_15m['velocity'] > 0) & (df_15m['close'] < anc['ma20'])
xl_base = df_15m['acc'] < 0
xs_base = df_15m['acc'] > 0

for t_fator in [0.7, 0.8, 0.9, 1.0, 1.2, 1.5, 2.0]:
    # Temperatura baixa = mercado frio = retração genuína (não pânico)
    filtro_frio = df_15m['temp'] < df_15m['temp_ma'] * t_fator
    # Temperatura alta = mercado quente = retração pode ser reversão real
    filtro_quente = df_15m['temp'] > df_15m['temp_ma'] * t_fator
    backtest(f"Div_TempBaixa_{t_fator}", df_15m, el_base & filtro_frio, xl_base, es_base & filtro_frio, xs_base)
    backtest(f"Div_TempQuente_{t_fator}", df_15m, el_base & filtro_quente, xl_base, es_base & filtro_quente, xs_base)

# ── Fase 2C: Filtros de Volume (Fluxo de Fluido) ─────────────────────────────
print("\n[2C] FILTROS DE VOLUME (MECÂNICA DOS FLUIDOS)")
print("─"*120)
for vz in [-1.0, -0.5, 0.0, 0.5, 1.0, 1.5]:
    filtro_vol = df_15m['vol_z'] > vz
    backtest(f"Div_VolZ>{vz}", df_15m, el_base & filtro_vol, xl_base, es_base & filtro_vol, xs_base)

# ── Fase 2D: Filtros de Reynolds (Turbulência) ───────────────────────────────
print("\n[2D] FILTROS DE REYNOLDS (TURBULÊNCIA)")
print("─"*120)
for re_fator in [0.5, 0.7, 0.8, 1.0, 1.2, 1.5]:
    # Fluxo laminar (baixa turbulência) = movimento mais previsível
    filtro_laminar = df_15m['reynolds'] < df_15m['reynolds_ma'] * re_fator
    filtro_turb = df_15m['reynolds'] > df_15m['reynolds_ma'] * re_fator
    backtest(f"Div_Laminar_Re{re_fator}", df_15m, el_base & filtro_laminar, xl_base, es_base & filtro_laminar, xs_base)

# ── Fase 2E: Filtros de RSI (Campo EM) ──────────────────────────────────────
print("\n[2E] FILTROS RSI (CAMPO ELETROMAGNÉTICO)")
print("─"*120)
for rsi_min, rsi_max in [(30,50),(40,60),(35,65),(45,55),(30,70),(20,80)]:
    filtro_rsi = (df_15m['rsi'] >= rsi_min) & (df_15m['rsi'] <= rsi_max)
    backtest(f"Div_RSI_{rsi_min}_{rsi_max}", df_15m, el_base & filtro_rsi, xl_base, es_base & filtro_rsi, xs_base)

# ── Fase 2F: Filtros de Horário (Sessões) ───────────────────────────────────
print("\n[2F] FILTROS DE SESSÃO DE MERCADO (UTC)")
print("─"*120)
hora = df_15m.index.hour
for h_ini, h_fim, nome_sess in [(0,8,'Asia'),(8,16,'Europa'),(16,24,'America'),(8,20,'EU_US'),(0,24,'24h')]:
    if h_ini == 0 and h_fim == 24:
        filtro_hora = pd.Series(True, index=df_15m.index)
    else:
        filtro_hora = pd.Series((hora >= h_ini) & (hora < h_fim), index=df_15m.index)
    backtest(f"Div_Sessao_{nome_sess}", df_15m, el_base & filtro_hora, xl_base, es_base & filtro_hora, xs_base)

# ── Fase 2G: Filtros de VWAP (Gravidade) ────────────────────────────────────
print("\n[2G] FILTROS VWAP (CAMPO GRAVITACIONAL)")
print("─"*120)
df_15m['dist_vwap'] = (df_15m['close'] - df_15m['vwap']) / df_15m['vwap']
for d in [0.001, 0.002, 0.005, 0.01, 0.02]:
    # Preço próximo do VWAP = zona de equilíbrio → divergência mais pura
    filtro_perto = df_15m['dist_vwap'].abs() < d
    filtro_longe = df_15m['dist_vwap'].abs() > d
    backtest(f"Div_VWAP_perto_{d}", df_15m, el_base & filtro_perto, xl_base, es_base & filtro_perto, xs_base)
    backtest(f"Div_VWAP_longe_{d}", df_15m, el_base & filtro_longe, xl_base, es_base & filtro_longe, xs_base)

# ── Fase 2H: Filtros de ATR (Amplitude de Onda) ─────────────────────────────
print("\n[2H] FILTROS ATR (AMPLITUDE DE ONDA)")
print("─"*120)
for atr_fator in [0.7, 0.8, 1.0, 1.2, 1.5, 2.0]:
    filtro_atr_baixo = df_15m['atr_norm'] < df_15m['atr_ma'] * atr_fator
    filtro_atr_alto  = df_15m['atr_norm'] > df_15m['atr_ma'] * atr_fator
    backtest(f"Div_ATR_baixo_{atr_fator}", df_15m, el_base & filtro_atr_baixo, xl_base, es_base & filtro_atr_baixo, xs_base)
    backtest(f"Div_ATR_alto_{atr_fator}", df_15m, el_base & filtro_atr_alto, xl_base, es_base & filtro_atr_alto, xs_base)

# ── Fase 2I: Combinações dos melhores filtros ────────────────────────────────
print("\n[2I] COMBINAÇÕES FÍSICAS COMPOSTAS")
print("─"*120)

# Descobrir melhores filtros individuais do resultado
if RESULTADOS:
    df_r = pd.DataFrame(RESULTADOS)
    df_r_sorted = df_r[df_r['trades'] > 500].sort_values('pf', ascending=False)

    # Compostos
    combos = [
        ("Comp_TempBaixa_VolAlto",  (df_15m['temp'] < df_15m['temp_ma'] * 0.9) & (df_15m['vol_z'] > 0.5)),
        ("Comp_Laminar_VolAlto",    (df_15m['reynolds'] < df_15m['reynolds_ma'] * 0.8) & (df_15m['vol_z'] > 0.0)),
        ("Comp_RSI_Neutro_VolAlto", (df_15m['rsi'] >= 40) & (df_15m['rsi'] <= 60) & (df_15m['vol_z'] > 0.0)),
        ("Comp_RSI_Neutro_TempBaixa", (df_15m['rsi'] >= 35) & (df_15m['rsi'] <= 65) & (df_15m['temp'] < df_15m['temp_ma'])),
        ("Comp_EU_US_TempBaixa",    pd.Series((hora >= 8) & (hora < 20), index=df_15m.index) & (df_15m['temp'] < df_15m['temp_ma'] * 1.0)),
        ("Comp_EU_US_VolAlto",      pd.Series((hora >= 8) & (hora < 20), index=df_15m.index) & (df_15m['vol_z'] > 0.0)),
        ("Comp_Tudo",               (df_15m['temp'] < df_15m['temp_ma'] * 1.0) & (df_15m['vol_z'] > -0.5) & (df_15m['rsi'] >= 35) & (df_15m['rsi'] <= 65)),
        ("Comp_RSI_40_60_Laminar",  (df_15m['rsi'] >= 40) & (df_15m['rsi'] <= 60) & (df_15m['reynolds'] < df_15m['reynolds_ma'])),
    ]

    for nome, filtro in combos:
        backtest(nome, df_15m, el_base & filtro, xl_base, es_base & filtro, xs_base)

# ── RELATÓRIO FINAL ─────────────────────────────────────────────────────────
print("\n" + "="*70)
print("RELATÓRIO FINAL — TOP 20 VARIANTES OTIMIZADAS")
print("="*70)

df_r = pd.DataFrame(RESULTADOS)
if len(df_r) > 0:
    aprovadas = df_r[(df_r['trades_dia'] >= 2) & (df_r['wr'] >= 50) & (df_r['pf'] >= 1.1)].sort_values('calmar', ascending=False)
    print(f"\nTotal variantes testadas: {len(df_r)}")
    print(f"Aprovadas (2/dia + WR≥50 + PF≥1.1): {len(aprovadas)}")

    print("\nTop 20 por Calmar Ratio:")
    print(f"{'#':<3} {'Nome':<60} {'T':>6} {'T/d':>5} {'WR':>6} {'PF':>7} {'Ret%':>12} {'Sh':>7} {'DD%':>6} {'Cal':>8}")
    print("─"*130)
    for i, (_, row) in enumerate(aprovadas.head(20).iterrows(), 1):
        print(f"{i:<3} {row['nome']:<60} {row['trades']:>6} {row['trades_dia']:>5.1f} {row['wr']:>6.1f} {row['pf']:>7.3f} {row['ret']:>12.0f} {row['sharpe']:>7.3f} {row['dd']:>6.1f} {row['calmar']:>8.2f}")

    df_r.sort_values('calmar', ascending=False).to_csv('/root/otimizacao_divergencia.csv', index=False)
    aprovadas.to_csv('/root/melhores_variantes_divergencia.csv', index=False)
    print("\nResultados salvos em:")
    print("  /root/otimizacao_divergencia.csv")
    print("  /root/melhores_variantes_divergencia.csv")

    # Melhor variante
    if len(aprovadas) > 0:
        melhor = aprovadas.iloc[0]
        print(f"\n{'='*70}")
        print(f"MELHOR VARIANTE: {melhor['nome']}")
        print(f"  Trades/dia : {melhor['trades_dia']:.2f}")
        print(f"  Win Rate   : {melhor['wr']:.1f}%")
        print(f"  PF         : {melhor['pf']:.3f}")
        print(f"  Sharpe     : {melhor['sharpe']:.3f}")
        print(f"  Max DD     : {melhor['dd']:.2f}%")
        print(f"  Calmar     : {melhor['calmar']:.2f}")
        print(f"  Retorno    : {melhor['ret']:.0f}%")
        print(f"{'='*70}")

print("\nOtimização concluída.")
