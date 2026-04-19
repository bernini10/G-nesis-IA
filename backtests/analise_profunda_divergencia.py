"""
ANÁLISE PROFUNDA — LEI DA DIVERGÊNCIA DE FASES
Estratégia: MTF_Divergencia_1h_15m
Lei: Quando onda macro (1h) mantém direção e micro (15m) diverge temporariamente
     → força restauradora retorna o preço à trajetória macro
"""
import pandas as pd
import numpy as np
import vectorbt as vbt
import warnings
warnings.filterwarnings('ignore')

print("="*70)
print("ANÁLISE PROFUNDA — LEI DA DIVERGÊNCIA DE FASES (1h/15m)")
print("="*70)

# ── Dados ──────────────────────────────────────────────────────────────────
df_15m = pd.read_parquet('/root/data/ohlcv/BTC_USDT_15m.parquet')['2020-01-01':'2025-12-31'].copy()
df_1h  = pd.read_parquet('/root/data/ohlcv/BTC_USDT_1h.parquet')['2020-01-01':'2025-12-31'].copy()

df_1h['velocity'] = df_1h['close'].pct_change()
df_1h['acc']      = df_1h['velocity'].diff()
df_1h['ma20']     = df_1h['close'].rolling(20).mean()

df_15m['velocity'] = df_15m['close'].pct_change()
df_15m['acc']      = df_15m['velocity'].diff()

anc = df_1h.reindex(df_15m.index, method='ffill')

# ── Sinais base ─────────────────────────────────────────────────────────────
ent_l = (anc['velocity'] > 0) & (df_15m['velocity'] < 0) & (df_15m['close'] > anc['ma20'])
ext_l = df_15m['acc'] < 0
ent_s = (anc['velocity'] < 0) & (df_15m['velocity'] > 0) & (df_15m['close'] < anc['ma20'])
ext_s = df_15m['acc'] > 0

# ── Backtest ────────────────────────────────────────────────────────────────
pf = vbt.Portfolio.from_signals(
    close=df_15m['close'],
    entries=ent_l, exits=ext_l,
    short_entries=ent_s, short_exits=ext_s,
    init_cash=10_000, fees=0.0006, freq='15T'
)

stats = pf.stats()
print("\n[MÉTRICAS GERAIS]")
print(stats.to_string())

# ── Análise por Ano ─────────────────────────────────────────────────────────
print("\n" + "─"*70)
print("[CONSISTÊNCIA ANO A ANO]")
print("─"*70)
print(f"{'Ano':<6} {'Trades':>8} {'T/Dia':>8} {'WR%':>8} {'PF':>8} {'Ret%':>12} {'Sharpe':>8} {'DD%':>8}")
print("─"*70)

for ano in range(2020, 2026):
    start = f'{ano}-01-01'
    end   = f'{ano}-12-31'
    df_y = df_15m[start:end].copy()
    anc_y = anc[start:end].copy()
    if len(df_y) < 100:
        continue

    el = (anc_y['velocity'] > 0) & (df_y['velocity'] < 0) & (df_y['close'] > anc_y['ma20'])
    xl = df_y['acc'] < 0
    es = (anc_y['velocity'] < 0) & (df_y['velocity'] > 0) & (df_y['close'] < anc_y['ma20'])
    xs = df_y['acc'] > 0

    try:
        pf_y = vbt.Portfolio.from_signals(
            close=df_y['close'],
            entries=el, exits=xl,
            short_entries=es, short_exits=xs,
            init_cash=10_000, fees=0.0006, freq='15T'
        )
        s = pf_y.stats()
        n = int(s.get('Total Trades', 0))
        dias = len(df_y) * 15 / (60 * 24)
        wr = float(s.get('Win Rate [%]', 0))
        ret = float(s.get('Total Return [%]', 0))
        sh = float(s.get('Sharpe Ratio', 0))
        dd = float(s.get('Max Drawdown [%]', 0))
        td = n/dias if dias > 0 else 0

        trades_df = pf_y.trades.records_readable
        g = trades_df[trades_df['PnL'] > 0]['PnL'].sum()
        p = abs(trades_df[trades_df['PnL'] < 0]['PnL'].sum())
        pf_val = g/p if p > 0 else 999

        print(f"{ano:<6} {n:>8} {td:>8.1f} {wr:>8.1f} {pf_val:>8.3f} {ret:>12.1f} {sh:>8.3f} {dd:>8.1f}")
    except Exception as e:
        print(f"{ano:<6} ERRO: {e}")

# ── Distribuição de Duração dos Trades ──────────────────────────────────────
print("\n" + "─"*70)
print("[DISTRIBUIÇÃO DE DURAÇÃO DOS TRADES (em períodos 15m)]")
print("─"*70)
try:
    trades_df = pf.trades.records_readable
    if 'Duration' in trades_df.columns:
        dur = trades_df['Duration']
        print(f"  Duração média  : {dur.mean():.1f} períodos ({dur.mean()*15:.0f} min)")
        print(f"  Duração mediana: {dur.median():.1f} períodos ({dur.median()*15:.0f} min)")
        print(f"  Duração mínima : {dur.min():.0f} períodos ({dur.min()*15:.0f} min)")
        print(f"  Duração máxima : {dur.max():.0f} períodos ({dur.max()*15:.0f} min)")
        bins = [0, 1, 2, 4, 8, 16, 32, 64, 999]
        labels = ['1p','2p','3-4p','5-8p','9-16p','17-32p','33-64p','65+p']
        dur_cat = pd.cut(dur, bins=bins, labels=labels)
        print("\n  Distribuição por duração:")
        for label, count in dur_cat.value_counts().sort_index().items():
            pct = count/len(dur)*100
            bar = '█' * int(pct/2)
            print(f"  {label:>8}: {count:>5} ({pct:>5.1f}%) {bar}")
except Exception as e:
    print(f"  Erro: {e}")

# ── Top/Bottom Trades ────────────────────────────────────────────────────────
print("\n" + "─"*70)
print("[TOP 10 MELHORES TRADES]")
print("─"*70)
try:
    trades_df = pf.trades.records_readable
    top10 = trades_df.nlargest(10, 'Return [%]')[['Entry Timestamp','Exit Timestamp','Size','PnL','Return [%]']]
    print(top10.to_string())
    print("\n[TOP 10 PIORES TRADES]")
    print("─"*70)
    bot10 = trades_df.nsmallest(10, 'Return [%]')[['Entry Timestamp','Exit Timestamp','Size','PnL','Return [%]']]
    print(bot10.to_string())
except Exception as e:
    print(f"  Erro: {e}")

# ── Sequências Máximas ───────────────────────────────────────────────────────
print("\n" + "─"*70)
print("[ANÁLISE DE SEQUÊNCIAS (STREAK)]")
print("─"*70)
try:
    trades_df = pf.trades.records_readable
    wins = (trades_df['PnL'] > 0).astype(int)
    # Maior streak de vitórias
    max_win_streak = 0
    cur = 0
    for w in wins:
        if w == 1:
            cur += 1
            max_win_streak = max(max_win_streak, cur)
        else:
            cur = 0

    # Maior streak de derrotas
    losses = (trades_df['PnL'] <= 0).astype(int)
    max_loss_streak = 0
    cur = 0
    for l in losses:
        if l == 1:
            cur += 1
            max_loss_streak = max(max_loss_streak, cur)
        else:
            cur = 0

    print(f"  Maior sequência de vitórias : {max_win_streak}")
    print(f"  Maior sequência de derrotas : {max_loss_streak}")

    # Distribuição de PnL
    print(f"\n  Ganho médio por trade (winner): ${trades_df[trades_df['PnL']>0]['PnL'].mean():.2f}")
    print(f"  Perda média por trade (loser) : ${abs(trades_df[trades_df['PnL']<=0]['PnL'].mean()):.2f}")
    print(f"  Razão ganho/perda média       : {trades_df[trades_df['PnL']>0]['PnL'].mean() / abs(trades_df[trades_df['PnL']<=0]['PnL'].mean()):.3f}x")
except Exception as e:
    print(f"  Erro: {e}")

# ── Análise por Sessão de Mercado ────────────────────────────────────────────
print("\n" + "─"*70)
print("[ANÁLISE POR SESSÃO DE MERCADO (UTC)]")
print("─"*70)
try:
    trades_df = pf.trades.records_readable
    trades_df['hora'] = pd.to_datetime(trades_df['Entry Timestamp']).dt.hour
    # Sessões: Ásia 0-8, Europa 8-16, América 16-24
    def sessao(h):
        if 0 <= h < 8: return 'Asia (0-8h)'
        elif 8 <= h < 16: return 'Europa (8-16h)'
        else: return 'America (16-24h)'
    trades_df['sessao'] = trades_df['hora'].apply(sessao)
    for sess, grp in trades_df.groupby('sessao'):
        n = len(grp)
        wr = (grp['PnL'] > 0).mean() * 100
        ret_medio = grp['Return [%]'].mean()
        g = grp[grp['PnL']>0]['PnL'].sum()
        p = abs(grp[grp['PnL']<=0]['PnL'].sum())
        pf_s = g/p if p > 0 else 999
        print(f"  {sess:<20}: {n:>5} trades | WR: {wr:>5.1f}% | PF: {pf_s:>6.3f} | Ret médio: {ret_medio:>7.3f}%")
except Exception as e:
    print(f"  Erro: {e}")

# ── Salvar trades completo ───────────────────────────────────────────────────
try:
    trades_df = pf.trades.records_readable
    trades_df.to_csv('/root/trades_divergencia_1h15m.csv', index=False)
    print(f"\n[OK] {len(trades_df)} trades salvos em /root/trades_divergencia_1h15m.csv")
except Exception as e:
    print(f"\n[ERRO] ao salvar trades: {e}")

print("\n" + "="*70)
print("ANÁLISE PROFUNDA CONCLUÍDA")
print("="*70)
