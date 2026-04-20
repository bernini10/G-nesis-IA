"""
MOTOR DE BUSCA EXAUSTIVO - INDICADORES TÉCNICOS CONSOLIDADOS
Objetivo: Encontrar estratégias HF com >= 2 trades/dia em 5 anos (>= 3650 trades)
Indicadores: RSI, MACD, Bollinger Bands, EMA/SMA cross, ATR, Stochastic,
             ADX, CCI, Williams %R, Donchian, VWAP, OBV, MFI, Ichimoku, SAR
"""

import pandas as pd
import numpy as np
import vectorbt as vbt
import warnings
warnings.filterwarnings('ignore')

# ─── CONFIGURAÇÃO ────────────────────────────────────────────────────────────
CAPITAL_INICIAL = 10_000
TAXA = 0.0006          # 0.06% maker+taker
MIN_TRADES = 3650      # 2 trades/dia x 5 anos
MIN_WIN_RATE = 0.50
MIN_PF = 1.10
RESULTADOS = []

DATA_DIR = '/root/lab_tecnico/data/ohlcv'

print("="*70)
print("MOTOR DE INDICADORES TÉCNICOS - BUSCA EXAUSTIVA HF BTC")
print("="*70)

# ─── CARREGAMENTO DE DADOS ───────────────────────────────────────────────────
print("\n[INIT] Carregando dados BTC...")
df_5m  = pd.read_parquet(f'{DATA_DIR}/BTC_USDT_5m.parquet')
df_15m = pd.read_parquet(f'{DATA_DIR}/BTC_USDT_15m.parquet')
df_30m = pd.read_parquet(f'{DATA_DIR}/BTC_USDT_30m.parquet')
df_1h  = pd.read_parquet(f'{DATA_DIR}/BTC_USDT_1h.parquet')

START = '2020-01-01'
END   = '2025-12-31'
df_5m  = df_5m[START:END].copy()
df_15m = df_15m[START:END].copy()
df_30m = df_30m[START:END].copy()
df_1h  = df_1h[START:END].copy()

ANOS = (df_5m.index[-1] - df_5m.index[0]).days / 365.25
print(f"   5m : {len(df_5m):,} velas | {df_5m.index[0].date()} → {df_5m.index[-1].date()}")
print(f"   15m: {len(df_15m):,} velas")
print(f"   30m: {len(df_30m):,} velas")
print(f"   1h : {len(df_1h):,} velas")
print(f"   Período: {ANOS:.1f} anos")

# ─── FUNÇÃO DE BACKTEST ──────────────────────────────────────────────────────
def rodar_backtest(nome, df, entries_long, exits_long, entries_short=None, exits_short=None, freq_candle='5T'):
    try:
        close = df['close']
        if entries_short is not None and exits_short is not None:
            pf = vbt.Portfolio.from_signals(
                close=close,
                entries=entries_long,
                exits=exits_long,
                short_entries=entries_short,
                short_exits=exits_short,
                init_cash=CAPITAL_INICIAL,
                fees=TAXA,
                freq=freq_candle
            )
        else:
            pf = vbt.Portfolio.from_signals(
                close=close,
                entries=entries_long,
                exits=exits_long,
                init_cash=CAPITAL_INICIAL,
                fees=TAXA,
                freq=freq_candle
            )
        stats = pf.stats()
        n_trades = int(stats.get('Total Trades', 0))
        if n_trades < 10:
            return None
        trades_dia = n_trades / (ANOS * 365)
        win_rate = float(stats.get('Win Rate [%]', 0)) / 100
        total_ret = float(stats.get('Total Return [%]', 0))
        sharpe = float(stats.get('Sharpe Ratio', 0))
        max_dd = float(stats.get('Max Drawdown [%]', 0))
        try:
            trades_df = pf.trades.records_readable
            ganhos = trades_df[trades_df['PnL'] > 0]['PnL'].sum()
            perdas = abs(trades_df[trades_df['PnL'] < 0]['PnL'].sum())
            pf_val = ganhos / perdas if perdas > 0 else 999
        except:
            pf_val = 0
        return {
            'nome': nome,
            'trades': n_trades,
            'trades_dia': round(trades_dia, 2),
            'win_rate': round(win_rate * 100, 1),
            'retorno_pct': round(total_ret, 2),
            'profit_factor': round(pf_val, 3),
            'sharpe': round(sharpe, 3),
            'max_dd': round(max_dd, 2),
        }
    except Exception as e:
        print(f"   ERRO em {nome}: {e}")
        return None

def registrar(r):
    if r is None:
        return
    RESULTADOS.append(r)
    emoji = "✅" if r['trades_dia'] >= 2 and r['win_rate'] >= 50 and r['profit_factor'] >= 1.1 else "  "
    print(f"  {emoji} {r['nome'][:55]:<55} | T:{r['trades']:>5} | {r['trades_dia']:>5.1f}/dia | WR:{r['win_rate']:>5.1f}% | PF:{r['profit_factor']:>6.3f} | Ret:{r['retorno_pct']:>8.1f}% | DD:{r['max_dd']:>6.1f}%")

# ─── FUNÇÕES DE INDICADORES ──────────────────────────────────────────────────

def calc_rsi(close, period=14):
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))

def calc_macd(close, fast=12, slow=26, signal=9):
    ema_fast = close.ewm(span=fast, adjust=False).mean()
    ema_slow = close.ewm(span=slow, adjust=False).mean()
    macd = ema_fast - ema_slow
    sig  = macd.ewm(span=signal, adjust=False).mean()
    hist = macd - sig
    return macd, sig, hist

def calc_bb(close, period=20, std=2.0):
    ma   = close.rolling(period).mean()
    sd   = close.rolling(period).std()
    upper = ma + std * sd
    lower = ma - std * sd
    return upper, ma, lower

def calc_atr(df, period=14):
    h, l, c = df['high'], df['low'], df['close']
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    return tr.rolling(period).mean()

def calc_stoch(df, k=14, d=3):
    lo = df['low'].rolling(k).min()
    hi = df['high'].rolling(k).max()
    pct_k = 100 * (df['close'] - lo) / (hi - lo + 1e-9)
    pct_d = pct_k.rolling(d).mean()
    return pct_k, pct_d

def calc_adx(df, period=14):
    h, l, c = df['high'], df['low'], df['close']
    plus_dm  = (h.diff()).clip(lower=0)
    minus_dm = (-l.diff()).clip(lower=0)
    mask = plus_dm < minus_dm
    plus_dm[mask] = 0
    mask2 = minus_dm <= plus_dm
    minus_dm[mask2] = 0
    atr = calc_atr(df, period)
    plus_di  = 100 * plus_dm.rolling(period).mean() / atr
    minus_di = 100 * minus_dm.rolling(period).mean() / atr
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di + 1e-9)
    adx = dx.rolling(period).mean()
    return adx, plus_di, minus_di

def calc_cci(df, period=20):
    tp = (df['high'] + df['low'] + df['close']) / 3
    ma = tp.rolling(period).mean()
    md = tp.rolling(period).apply(lambda x: np.mean(np.abs(x - x.mean())), raw=True)
    return (tp - ma) / (0.015 * md + 1e-9)

def calc_williams_r(df, period=14):
    hi = df['high'].rolling(period).max()
    lo = df['low'].rolling(period).min()
    return -100 * (hi - df['close']) / (hi - lo + 1e-9)

def calc_obv(df):
    direction = np.sign(df['close'].diff())
    return (direction * df['volume']).cumsum()

def calc_mfi(df, period=14):
    tp = (df['high'] + df['low'] + df['close']) / 3
    mf = tp * df['volume']
    pos = mf.where(tp > tp.shift(1), 0).rolling(period).sum()
    neg = mf.where(tp < tp.shift(1), 0).rolling(period).sum()
    return 100 - 100 / (1 + pos / (neg + 1e-9))

def calc_donchian(df, period=20):
    return df['high'].rolling(period).max(), df['low'].rolling(period).min()

def calc_sar(df, af_start=0.02, af_step=0.02, af_max=0.2):
    close = df['close'].values
    high  = df['high'].values
    low   = df['low'].values
    n = len(close)
    sar = np.zeros(n)
    ep  = np.zeros(n)
    af  = af_start
    bull = True
    sar[0] = low[0]
    ep[0]  = high[0]
    for i in range(1, n):
        sar[i] = sar[i-1] + af * (ep[i-1] - sar[i-1])
        if bull:
            sar[i] = min(sar[i], low[i-1], low[max(0,i-2)])
            if low[i] < sar[i]:
                bull = False
                sar[i] = ep[i-1]
                ep[i]  = low[i]
                af = af_start
            else:
                if high[i] > ep[i-1]:
                    ep[i] = high[i]
                    af = min(af + af_step, af_max)
                else:
                    ep[i] = ep[i-1]
        else:
            sar[i] = max(sar[i], high[i-1], high[max(0,i-2)])
            if high[i] > sar[i]:
                bull = True
                sar[i] = ep[i-1]
                ep[i]  = high[i]
                af = af_start
            else:
                if low[i] < ep[i-1]:
                    ep[i] = low[i]
                    af = min(af + af_step, af_max)
                else:
                    ep[i] = ep[i-1]
    return pd.Series(sar, index=df.index), pd.Series([bull]*n, index=df.index)

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCO 1: RSI
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "─"*70)
print("[IND 1] RSI — Reversão de sobrevenda/sobrecompra + cruzamento de linha média")
print("─"*70)

for tf_nome, df, freq in [('5m', df_5m, '5T'), ('15m', df_15m, '15T'), ('30m', df_30m, '30T'), ('1h', df_1h, '1H')]:
    df = df.copy()
    for period in [7, 9, 14, 21]:
        rsi = calc_rsi(df['close'], period)
        for ob, os_ in [(70,30),(65,35),(60,40)]:
            # Reversão clássica
            ent_l = (rsi.shift(1) < os_) & (rsi >= os_)
            ext_l = (rsi > ob)
            ent_s = (rsi.shift(1) > ob) & (rsi <= ob)
            ext_s = (rsi < os_)
            registrar(rodar_backtest(f'RSI_{tf_nome}_p{period}_OB{ob}_OS{os_}', df, ent_l, ext_l, ent_s, ext_s, freq))
        # Cruzamento linha 50
        ent_l = (rsi.shift(1) < 50) & (rsi >= 50)
        ext_l = (rsi < 50)
        ent_s = (rsi.shift(1) > 50) & (rsi <= 50)
        ext_s = (rsi > 50)
        registrar(rodar_backtest(f'RSI_{tf_nome}_p{period}_cross50', df, ent_l, ext_l, ent_s, ext_s, freq))

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCO 2: MACD
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "─"*70)
print("[IND 2] MACD — Cruzamento de linha + histograma")
print("─"*70)

for tf_nome, df, freq in [('5m', df_5m, '5T'), ('15m', df_15m, '15T'), ('30m', df_30m, '30T'), ('1h', df_1h, '1H')]:
    df = df.copy()
    for fast, slow, sig in [(12,26,9),(5,13,4),(8,21,5),(3,10,3)]:
        macd, signal, hist = calc_macd(df['close'], fast, slow, sig)
        # Cruzamento MACD x Signal
        ent_l = (macd.shift(1) < signal.shift(1)) & (macd >= signal)
        ext_l = (macd < signal)
        ent_s = (macd.shift(1) > signal.shift(1)) & (macd <= signal)
        ext_s = (macd > signal)
        registrar(rodar_backtest(f'MACD_{tf_nome}_{fast}_{slow}_{sig}_cross', df, ent_l, ext_l, ent_s, ext_s, freq))
        # Histograma invertendo
        ent_l = (hist.shift(1) < 0) & (hist >= 0)
        ext_l = (hist < 0)
        ent_s = (hist.shift(1) > 0) & (hist <= 0)
        ext_s = (hist > 0)
        registrar(rodar_backtest(f'MACD_{tf_nome}_{fast}_{slow}_{sig}_hist', df, ent_l, ext_l, ent_s, ext_s, freq))
        # MACD cruzando zero
        ent_l = (macd.shift(1) < 0) & (macd >= 0)
        ext_l = (macd < 0)
        ent_s = (macd.shift(1) > 0) & (macd <= 0)
        ext_s = (macd > 0)
        registrar(rodar_backtest(f'MACD_{tf_nome}_{fast}_{slow}_{sig}_zero', df, ent_l, ext_l, ent_s, ext_s, freq))

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCO 3: BOLLINGER BANDS
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "─"*70)
print("[IND 3] BOLLINGER BANDS — Toque de banda + squeeze + rejeição de média")
print("─"*70)

for tf_nome, df, freq in [('5m', df_5m, '5T'), ('15m', df_15m, '15T'), ('30m', df_30m, '30T'), ('1h', df_1h, '1H')]:
    df = df.copy()
    for period in [10, 20, 30]:
        for n_std in [1.5, 2.0, 2.5]:
            upper, mid, lower = calc_bb(df['close'], period, n_std)
            # Reversão: toque de banda inferior → long
            ent_l = (df['close'].shift(1) < lower.shift(1)) & (df['close'] >= lower)
            ext_l = (df['close'] >= mid)
            ent_s = (df['close'].shift(1) > upper.shift(1)) & (df['close'] <= upper)
            ext_s = (df['close'] <= mid)
            registrar(rodar_backtest(f'BB_{tf_nome}_p{period}_std{n_std}_rev', df, ent_l, ext_l, ent_s, ext_s, freq))
            # Breakout: rompimento de banda superior → long
            ent_l = (df['close'].shift(1) <= upper.shift(1)) & (df['close'] > upper)
            ext_l = (df['close'] < mid)
            ent_s = (df['close'].shift(1) >= lower.shift(1)) & (df['close'] < lower)
            ext_s = (df['close'] > mid)
            registrar(rodar_backtest(f'BB_{tf_nome}_p{period}_std{n_std}_brk', df, ent_l, ext_l, ent_s, ext_s, freq))

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCO 4: EMA / SMA CROSSOVERS
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "─"*70)
print("[IND 4] EMA/SMA CROSSOVERS — Golden cross, death cross, multi-MA")
print("─"*70)

for tf_nome, df, freq in [('5m', df_5m, '5T'), ('15m', df_15m, '15T'), ('30m', df_30m, '30T'), ('1h', df_1h, '1H')]:
    df = df.copy()
    cross_pairs = [(5,20),(8,21),(9,26),(10,50),(20,50),(20,100),(50,200),(5,13),(3,8)]
    for fast, slow in cross_pairs:
        for ma_type in ['ema', 'sma']:
            if ma_type == 'ema':
                ma_fast = df['close'].ewm(span=fast, adjust=False).mean()
                ma_slow = df['close'].ewm(span=slow, adjust=False).mean()
            else:
                ma_fast = df['close'].rolling(fast).mean()
                ma_slow = df['close'].rolling(slow).mean()
            ent_l = (ma_fast.shift(1) <= ma_slow.shift(1)) & (ma_fast > ma_slow)
            ext_l = (ma_fast < ma_slow)
            ent_s = (ma_fast.shift(1) >= ma_slow.shift(1)) & (ma_fast < ma_slow)
            ext_s = (ma_fast > ma_slow)
            registrar(rodar_backtest(f'{ma_type.upper()}_cross_{tf_nome}_{fast}x{slow}', df, ent_l, ext_l, ent_s, ext_s, freq))
    # Preço vs EMA
    for period in [8, 20, 50, 100, 200]:
        ema = df['close'].ewm(span=period, adjust=False).mean()
        ent_l = (df['close'].shift(1) < ema.shift(1)) & (df['close'] >= ema)
        ext_l = (df['close'] < ema)
        ent_s = (df['close'].shift(1) > ema.shift(1)) & (df['close'] <= ema)
        ext_s = (df['close'] > ema)
        registrar(rodar_backtest(f'Price_vs_EMA{period}_{tf_nome}', df, ent_l, ext_l, ent_s, ext_s, freq))

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCO 5: STOCHASTIC
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "─"*70)
print("[IND 5] STOCHASTIC — Reversão de sobrecompra/sobrevenda + cruzamento K/D")
print("─"*70)

for tf_nome, df, freq in [('5m', df_5m, '5T'), ('15m', df_15m, '15T'), ('30m', df_30m, '30T'), ('1h', df_1h, '1H')]:
    df = df.copy()
    for k, d in [(5,3),(9,3),(14,3),(14,5)]:
        pct_k, pct_d = calc_stoch(df, k, d)
        for ob, os_ in [(80,20),(75,25),(70,30)]:
            # Reversão clássica
            ent_l = (pct_k.shift(1) < os_) & (pct_k >= os_)
            ext_l = (pct_k > ob)
            ent_s = (pct_k.shift(1) > ob) & (pct_k <= ob)
            ext_s = (pct_k < os_)
            registrar(rodar_backtest(f'STOCH_{tf_nome}_k{k}_d{d}_rev{ob}', df, ent_l, ext_l, ent_s, ext_s, freq))
            # Cruzamento K/D
            ent_l = (pct_k.shift(1) <= pct_d.shift(1)) & (pct_k > pct_d) & (pct_k < os_ + 20)
            ext_l = (pct_k < pct_d) & (pct_k > ob - 20)
            ent_s = (pct_k.shift(1) >= pct_d.shift(1)) & (pct_k < pct_d) & (pct_k > ob - 20)
            ext_s = (pct_k > pct_d) & (pct_k < os_ + 20)
            registrar(rodar_backtest(f'STOCH_{tf_nome}_k{k}_d{d}_cross{ob}', df, ent_l, ext_l, ent_s, ext_s, freq))

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCO 6: ADX + DI
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "─"*70)
print("[IND 6] ADX — Força de tendência + cruzamento +DI/-DI")
print("─"*70)

for tf_nome, df, freq in [('5m', df_5m, '5T'), ('15m', df_15m, '15T'), ('30m', df_30m, '30T'), ('1h', df_1h, '1H')]:
    df = df.copy()
    for period in [7, 14, 21]:
        adx, plus_di, minus_di = calc_adx(df, period)
        for adx_thresh in [20, 25, 30]:
            # +DI/-DI cross com filtro ADX
            ent_l = (plus_di.shift(1) <= minus_di.shift(1)) & (plus_di > minus_di) & (adx > adx_thresh)
            ext_l = (plus_di < minus_di)
            ent_s = (plus_di.shift(1) >= minus_di.shift(1)) & (plus_di < minus_di) & (adx > adx_thresh)
            ext_s = (plus_di > minus_di)
            registrar(rodar_backtest(f'ADX_{tf_nome}_p{period}_th{adx_thresh}', df, ent_l, ext_l, ent_s, ext_s, freq))
        # ADX crescendo = tendência se formando
        ent_l = (adx > adx.shift(3)) & (plus_di > minus_di)
        ext_l = (adx < adx.shift(3)) | (plus_di < minus_di)
        registrar(rodar_backtest(f'ADX_{tf_nome}_p{period}_rise_long', df, ent_l, ext_l, freq=freq))

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCO 7: CCI + WILLIAMS %R
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "─"*70)
print("[IND 7] CCI + WILLIAMS %R — Indicadores de momento extremo")
print("─"*70)

for tf_nome, df, freq in [('5m', df_5m, '5T'), ('15m', df_15m, '15T'), ('30m', df_30m, '30T'), ('1h', df_1h, '1H')]:
    df = df.copy()
    for period in [14, 20]:
        cci = calc_cci(df, period)
        for cci_thresh in [100, 150, 200]:
            ent_l = (cci.shift(1) < -cci_thresh) & (cci >= -cci_thresh)
            ext_l = (cci > cci_thresh)
            ent_s = (cci.shift(1) > cci_thresh) & (cci <= cci_thresh)
            ext_s = (cci < -cci_thresh)
            registrar(rodar_backtest(f'CCI_{tf_nome}_p{period}_th{cci_thresh}', df, ent_l, ext_l, ent_s, ext_s, freq))
        wr = calc_williams_r(df, period)
        for ob, os_ in [(-20,-80),(-15,-85),(-25,-75)]:
            ent_l = (wr.shift(1) < os_) & (wr >= os_)
            ext_l = (wr > ob)
            ent_s = (wr.shift(1) > ob) & (wr <= ob)
            ext_s = (wr < os_)
            registrar(rodar_backtest(f'WR_{tf_nome}_p{period}_ob{ob}', df, ent_l, ext_l, ent_s, ext_s, freq))

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCO 8: OBV + MFI (volume)
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "─"*70)
print("[IND 8] OBV + MFI — Confirmação de volume")
print("─"*70)

for tf_nome, df, freq in [('5m', df_5m, '5T'), ('15m', df_15m, '15T'), ('30m', df_30m, '30T'), ('1h', df_1h, '1H')]:
    df = df.copy()
    obv = calc_obv(df)
    for period in [10, 20]:
        obv_ma = obv.rolling(period).mean()
        # OBV cruzando sua própria MA
        ent_l = (obv.shift(1) <= obv_ma.shift(1)) & (obv > obv_ma)
        ext_l = (obv < obv_ma)
        ent_s = (obv.shift(1) >= obv_ma.shift(1)) & (obv < obv_ma)
        ext_s = (obv > obv_ma)
        registrar(rodar_backtest(f'OBV_{tf_nome}_ma{period}', df, ent_l, ext_l, ent_s, ext_s, freq))
    for period in [14, 20]:
        mfi = calc_mfi(df, period)
        for ob, os_ in [(80,20),(75,25),(70,30)]:
            ent_l = (mfi.shift(1) < os_) & (mfi >= os_)
            ext_l = (mfi > ob)
            ent_s = (mfi.shift(1) > ob) & (mfi <= ob)
            ext_s = (mfi < os_)
            registrar(rodar_backtest(f'MFI_{tf_nome}_p{period}_ob{ob}', df, ent_l, ext_l, ent_s, ext_s, freq))

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCO 9: DONCHIAN CHANNEL
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "─"*70)
print("[IND 9] DONCHIAN — Breakout de canal (Turtle Trading)")
print("─"*70)

for tf_nome, df, freq in [('5m', df_5m, '5T'), ('15m', df_15m, '15T'), ('30m', df_30m, '30T'), ('1h', df_1h, '1H')]:
    df = df.copy()
    for period in [10, 20, 55]:
        don_hi, don_lo = calc_donchian(df, period)
        # Breakout clássico (saída em canal menor)
        exit_period = max(5, period // 2)
        exit_hi, exit_lo = calc_donchian(df, exit_period)
        ent_l = df['close'] > don_hi.shift(1)
        ext_l = df['close'] < exit_lo.shift(1)
        ent_s = df['close'] < don_lo.shift(1)
        ext_s = df['close'] > exit_hi.shift(1)
        registrar(rodar_backtest(f'DON_{tf_nome}_p{period}_ex{exit_period}', df, ent_l, ext_l, ent_s, ext_s, freq))

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCO 10: PARABOLIC SAR
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "─"*70)
print("[IND 10] SAR PARABÓLICO — Inversão de tendência")
print("─"*70)

for tf_nome, df, freq in [('5m', df_5m, '5T'), ('15m', df_15m, '15T'), ('30m', df_30m, '30T'), ('1h', df_1h, '1H')]:
    df = df.copy()
    for af_s, af_m in [(0.02, 0.2), (0.01, 0.1), (0.03, 0.3), (0.02, 0.1)]:
        sar, bull = calc_sar(df, af_s, 0.02, af_m)
        ent_l = (~bull.shift(1)) & bull
        ext_l = ~bull
        ent_s = bull.shift(1) & (~bull)
        ext_s = bull
        registrar(rodar_backtest(f'SAR_{tf_nome}_af{af_s}_max{af_m}', df, ent_l, ext_l, ent_s, ext_s, freq))
        # SAR + preço confirmação
        ent_l2 = ent_l & (df['close'] > sar)
        ent_s2 = ent_s & (df['close'] < sar)
        registrar(rodar_backtest(f'SAR_{tf_nome}_af{af_s}_max{af_m}_conf', df, ent_l2, ext_l, ent_s2, ext_s, freq))

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCO 11: COMBINAÇÕES MULTI-INDICADOR
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "─"*70)
print("[IND 11] MULTI-INDICADOR — RSI + MACD, BB + RSI, EMA + RSI, Stoch + MACD")
print("─"*70)

for tf_nome, df, freq in [('5m', df_5m, '5T'), ('15m', df_15m, '15T'), ('30m', df_30m, '30T'), ('1h', df_1h, '1H')]:
    df = df.copy()
    rsi14 = calc_rsi(df['close'], 14)
    rsi7  = calc_rsi(df['close'], 7)
    macd_l, macd_s, macd_h = calc_macd(df['close'])
    bb_up, bb_mid, bb_lo = calc_bb(df['close'], 20, 2.0)
    ema20 = df['close'].ewm(span=20, adjust=False).mean()
    ema50 = df['close'].ewm(span=50, adjust=False).mean()
    pct_k, pct_d = calc_stoch(df)

    # RSI + MACD hist
    ent_l = (rsi14 < 50) & (macd_h > 0) & (macd_h > macd_h.shift(1))
    ext_l = (rsi14 > 70) | (macd_h < 0)
    ent_s = (rsi14 > 50) & (macd_h < 0) & (macd_h < macd_h.shift(1))
    ext_s = (rsi14 < 30) | (macd_h > 0)
    registrar(rodar_backtest(f'RSI14_MACDhist_{tf_nome}', df, ent_l, ext_l, ent_s, ext_s, freq))

    # BB lower touch + RSI oversold
    ent_l = (df['close'] < bb_lo) & (rsi14 < 35)
    ext_l = (df['close'] > bb_mid) | (rsi14 > 60)
    ent_s = (df['close'] > bb_up) & (rsi14 > 65)
    ext_s = (df['close'] < bb_mid) | (rsi14 < 40)
    registrar(rodar_backtest(f'BB_RSI_{tf_nome}', df, ent_l, ext_l, ent_s, ext_s, freq))

    # EMA trend + RSI pullback
    ent_l = (ema20 > ema50) & (rsi14 < 45) & (rsi14 > 30)
    ext_l = (ema20 < ema50) | (rsi14 > 65)
    ent_s = (ema20 < ema50) & (rsi14 > 55) & (rsi14 < 70)
    ext_s = (ema20 > ema50) | (rsi14 < 35)
    registrar(rodar_backtest(f'EMA_RSI_{tf_nome}', df, ent_l, ext_l, ent_s, ext_s, freq))

    # Stoch + MACD cross
    ent_l = (pct_k < 30) & (pct_k > pct_d) & (macd_l > macd_s)
    ext_l = (pct_k > 70) | (macd_l < macd_s)
    ent_s = (pct_k > 70) & (pct_k < pct_d) & (macd_l < macd_s)
    ext_s = (pct_k < 30) | (macd_l > macd_s)
    registrar(rodar_backtest(f'STOCH_MACD_{tf_nome}', df, ent_l, ext_l, ent_s, ext_s, freq))

    # RSI7 fast + EMA trend
    ent_l = (rsi7 < 35) & (df['close'] > ema50)
    ext_l = (rsi7 > 65) | (df['close'] < ema50)
    ent_s = (rsi7 > 65) & (df['close'] < ema50)
    ext_s = (rsi7 < 35) | (df['close'] > ema50)
    registrar(rodar_backtest(f'RSI7_EMA50_{tf_nome}', df, ent_l, ext_l, ent_s, ext_s, freq))

    # 3x EMA ribbon
    ema8  = df['close'].ewm(span=8,  adjust=False).mean()
    ema21 = df['close'].ewm(span=21, adjust=False).mean()
    ema55 = df['close'].ewm(span=55, adjust=False).mean()
    ent_l = (ema8 > ema21) & (ema21 > ema55) & (ema8.shift(1) <= ema21.shift(1))
    ext_l = (ema8 < ema21)
    ent_s = (ema8 < ema21) & (ema21 < ema55) & (ema8.shift(1) >= ema21.shift(1))
    ext_s = (ema8 > ema21)
    registrar(rodar_backtest(f'EMA_ribbon_8_21_55_{tf_nome}', df, ent_l, ext_l, ent_s, ext_s, freq))

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCO 12: MULTI-TIMEFRAME (indicadores)
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "─"*70)
print("[IND 12] MULTI-TIMEFRAME — Tendência 1h confirma entrada em 15m/5m")
print("─"*70)

# 1h como ancôra, 15m como execução
df_anc = df_1h.copy()
df_exec = df_15m.copy()

rsi_anc  = calc_rsi(df_anc['close'], 14).reindex(df_exec.index, method='ffill')
ema50_anc = df_anc['close'].ewm(span=50, adjust=False).mean().reindex(df_exec.index, method='ffill')
ema20_anc = df_anc['close'].ewm(span=20, adjust=False).mean().reindex(df_exec.index, method='ffill')
macd_anc, sig_anc, hist_anc = calc_macd(df_anc['close'])
hist_anc = hist_anc.reindex(df_exec.index, method='ffill')

for exec_period in [7, 9, 14]:
    rsi_exec = calc_rsi(df_exec['close'], exec_period)
    macd_e, sig_e, hist_e = calc_macd(df_exec['close'], 5, 13, 4)
    ema20_e = df_exec['close'].ewm(span=20, adjust=False).mean()
    pct_k_e, pct_d_e = calc_stoch(df_exec)

    # RSI 1h tendência + RSI 15m reversão
    ent_l = (rsi_anc > 50) & (rsi_exec < 40) & (rsi_exec > rsi_exec.shift(1))
    ext_l = (rsi_exec > 65) | (rsi_anc < 45)
    ent_s = (rsi_anc < 50) & (rsi_exec > 60) & (rsi_exec < rsi_exec.shift(1))
    ext_s = (rsi_exec < 35) | (rsi_anc > 55)
    registrar(rodar_backtest(f'MTF_RSI_1h15m_p{exec_period}', df_exec, ent_l, ext_l, ent_s, ext_s, '15T'))

    # EMA 1h trend + MACD 15m entry
    ent_l = (df_exec['close'] > ema50_anc) & (hist_e > 0) & (hist_e > hist_e.shift(1))
    ext_l = (hist_e < 0) | (df_exec['close'] < ema50_anc)
    ent_s = (df_exec['close'] < ema50_anc) & (hist_e < 0) & (hist_e < hist_e.shift(1))
    ext_s = (hist_e > 0) | (df_exec['close'] > ema50_anc)
    registrar(rodar_backtest(f'MTF_EMA1h_MACD15m_p{exec_period}', df_exec, ent_l, ext_l, ent_s, ext_s, '15T'))

    # MACD 1h + Stoch 15m
    ent_l = (hist_anc > 0) & (pct_k_e < 30) & (pct_k_e > pct_d_e)
    ext_l = (hist_anc < 0) | (pct_k_e > 75)
    ent_s = (hist_anc < 0) & (pct_k_e > 70) & (pct_k_e < pct_d_e)
    ext_s = (hist_anc > 0) | (pct_k_e < 25)
    registrar(rodar_backtest(f'MTF_MACD1h_Stoch15m_p{exec_period}', df_exec, ent_l, ext_l, ent_s, ext_s, '15T'))

# 1h como âncora, 5m como execução
df_exec5 = df_5m.copy()
rsi_anc5  = calc_rsi(df_anc['close'], 14).reindex(df_exec5.index, method='ffill')
ema50_anc5 = df_anc['close'].ewm(span=50, adjust=False).mean().reindex(df_exec5.index, method='ffill')
hist_anc5 = hist_anc.reindex(df_exec5.index, method='ffill')

for exec_period in [7, 9]:
    rsi_e5 = calc_rsi(df_exec5['close'], exec_period)
    macd_e5, sig_e5, hist_e5 = calc_macd(df_exec5['close'], 5, 13, 4)
    pct_k5, pct_d5 = calc_stoch(df_exec5, 5, 3)

    ent_l = (rsi_anc5 > 50) & (rsi_e5 < 38) & (rsi_e5 > rsi_e5.shift(1))
    ext_l = (rsi_e5 > 65) | (rsi_anc5 < 45)
    ent_s = (rsi_anc5 < 50) & (rsi_e5 > 62) & (rsi_e5 < rsi_e5.shift(1))
    ext_s = (rsi_e5 < 35) | (rsi_anc5 > 55)
    registrar(rodar_backtest(f'MTF_RSI_1h5m_p{exec_period}', df_exec5, ent_l, ext_l, ent_s, ext_s, '5T'))

    ent_l = (df_exec5['close'] > ema50_anc5) & (hist_e5 > 0) & (hist_e5 > hist_e5.shift(1))
    ext_l = (hist_e5 < 0) | (df_exec5['close'] < ema50_anc5)
    ent_s = (df_exec5['close'] < ema50_anc5) & (hist_e5 < 0) & (hist_e5 < hist_e5.shift(1))
    ext_s = (hist_e5 > 0) | (df_exec5['close'] > ema50_anc5)
    registrar(rodar_backtest(f'MTF_EMA1h_MACD5m_p{exec_period}', df_exec5, ent_l, ext_l, ent_s, ext_s, '5T'))

# ═══════════════════════════════════════════════════════════════════════════════
# RESULTADO FINAL
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "="*70)
print("RESULTADO FINAL")
print("="*70)

df_res = pd.DataFrame(RESULTADOS)
if not df_res.empty:
    df_res.to_csv('/root/lab_tecnico/resultados/resultados_indicadores_hf.csv', index=False)

    aprovadas = df_res[
        (df_res['trades_dia'] >= 2) &
        (df_res['win_rate']   >= 50) &
        (df_res['profit_factor'] >= 1.1)
    ].sort_values('profit_factor', ascending=False)

    print(f"\nTotal testado: {len(df_res)} estratégias")
    print(f"Aprovadas (T/dia>=2, WR>=50%, PF>=1.10): {len(aprovadas)}\n")

    if not aprovadas.empty:
        aprovadas.to_csv('/root/lab_tecnico/resultados/candidatas_aprovadas.csv', index=False)
        print(aprovadas.to_string(index=False))

    print("\nTop 20 por Profit Factor:")
    print(df_res.nlargest(20, 'profit_factor').to_string(index=False))
else:
    print("Nenhum resultado coletado.")
