"""
MOTOR DE BUSCA EXAUSTIVO - FÍSICA DETERMINÍSTICA APLICADA AO MERCADO
Objetivo: Encontrar estratégias HF com >= 2 trades/dia em 5 anos (>= 3650 trades)
Autor: Gênesis IA
Leis aplicadas: Newton, Termodinâmica, Ondas, Fluidos, Gravitação, Eletromagnetismo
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
MIN_WIN_RATE = 0.50    # Mínimo 50% win rate
MIN_PF = 1.10          # Mínimo Profit Factor 1.10
RESULTADOS = []

print("="*70)
print("MOTOR DE FÍSICA DETERMINÍSTICA - BUSCA EXAUSTIVA HF BTC")
print("="*70)

# ─── CARREGAMENTO DE DADOS ───────────────────────────────────────────────────
print("\n[1/8] Carregando dados BTC...")
df_5m  = pd.read_parquet('/root/data/ohlcv/BTC_USDT_5m.parquet')
df_15m = pd.read_parquet('/root/data/ohlcv/BTC_USDT_15m.parquet')
df_30m = pd.read_parquet('/root/data/ohlcv/BTC_USDT_30m.parquet')
df_1h  = pd.read_parquet('/root/data/ohlcv/BTC_USDT_1h.parquet')

# Limitar ao mesmo período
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

        # Profit Factor via trades
        try:
            trades_df = pf.trades.records_readable
            ganhos = trades_df[trades_df['PnL'] > 0]['PnL'].sum()
            perdas = abs(trades_df[trades_df['PnL'] < 0]['PnL'].sum())
            pf_val = ganhos / perdas if perdas > 0 else 999
        except:
            pf_val = 0

        resultado = {
            'nome': nome,
            'trades': n_trades,
            'trades_dia': round(trades_dia, 2),
            'win_rate': round(win_rate * 100, 1),
            'retorno_pct': round(total_ret, 2),
            'profit_factor': round(pf_val, 3),
            'sharpe': round(sharpe, 3),
            'max_dd': round(max_dd, 2),
        }
        return resultado
    except Exception as e:
        print(f"   ERRO em {nome}: {e}")
        return None

def registrar(r):
    if r is None:
        return
    RESULTADOS.append(r)
    emoji = "✅" if r['trades_dia'] >= 2 and r['win_rate'] >= 50 and r['profit_factor'] >= 1.1 else "  "
    print(f"  {emoji} {r['nome'][:55]:<55} | T:{r['trades']:>5} | {r['trades_dia']:>5.1f}/dia | WR:{r['win_rate']:>5.1f}% | PF:{r['profit_factor']:>6.3f} | Ret:{r['retorno_pct']:>8.1f}% | DD:{r['max_dd']:>6.1f}%")

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCO 1: MECÂNICA CLÁSSICA - LEIS DE NEWTON
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "─"*70)
print("[LEI 1] MECÂNICA CLÁSSICA - NEWTON: Inércia, Força, Ação-Reação")
print("─"*70)

# Preparar física base para cada timeframe
for tf_nome, df in [('5m', df_5m), ('15m', df_15m), ('30m', df_30m)]:
    df = df.copy()
    df['velocity']     = df['close'].pct_change()
    df['acceleration'] = df['velocity'].diff()
    df['jerk']         = df['acceleration'].diff()  # Derivada 3ª = variação da aceleração
    df['momentum']     = df['close'].pct_change(5)   # Momentum 5 períodos
    df['momentum_10']  = df['close'].pct_change(10)
    df['momentum_20']  = df['close'].pct_change(20)

    # ── Newton 1: Inércia (trend following puro) ──
    # "Um corpo em movimento tende a continuar em movimento"
    for win in [3, 5, 8, 10, 15, 20]:
        vel_ma = df['velocity'].rolling(win).mean()
        ent_l = (df['velocity'] > 0) & (vel_ma > 0) & (df['acceleration'] > 0)
        ext_l = (df['velocity'] < 0) | (df['acceleration'] < 0)
        ent_s = (df['velocity'] < 0) & (vel_ma < 0) & (df['acceleration'] < 0)
        ext_s = (df['velocity'] > 0) | (df['acceleration'] > 0)
        r = rodar_backtest(f"Newton1_Inercia_{tf_nome}_win{win}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
        registrar(r)

    # ── Newton 2: F=ma - Volume como massa ──
    # "Força = Massa (Volume) × Aceleração"
    df['forca'] = df['volume'].rolling(10).mean() * df['acceleration']
    df['forca_norm'] = df['forca'] / df['forca'].rolling(100).std()
    for limiar in [0.3, 0.5, 0.8, 1.0, 1.5]:
        ent_l = df['forca_norm'] > limiar
        ext_l = df['forca_norm'] < 0
        ent_s = df['forca_norm'] < -limiar
        ext_s = df['forca_norm'] > 0
        r = rodar_backtest(f"Newton2_Forca_{tf_nome}_L{limiar}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
        registrar(r)

    # ── Newton 3: Ação-Reação (mean reversion extremo) ──
    # "Para toda ação há reação igual e oposta"
    vel_std = df['velocity'].rolling(50).std()
    vel_mean = df['velocity'].rolling(50).mean()
    for zscore in [1.5, 2.0, 2.5, 3.0]:
        desvio = (df['velocity'] - vel_mean) / (vel_std + 1e-10)
        ent_l = desvio < -zscore   # Reação: após queda extrema, compra
        ext_l = desvio > 0
        ent_s = desvio > zscore    # Reação: após alta extrema, vende
        ext_s = desvio < 0
        r = rodar_backtest(f"Newton3_ReacaoMR_{tf_nome}_z{zscore}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
        registrar(r)

    # ── Momento Linear: p = m*v (Volume × Velocidade) ──
    df['momento_linear'] = df['volume'] * df['velocity']
    df['momento_norm'] = df['momento_linear'] / df['momento_linear'].rolling(100).std()
    for limiar in [0.5, 1.0, 1.5, 2.0]:
        ent_l = df['momento_norm'] > limiar
        ext_l = df['momento_norm'] < 0
        ent_s = df['momento_norm'] < -limiar
        ext_s = df['momento_norm'] > 0
        r = rodar_backtest(f"MomentoLinear_{tf_nome}_L{limiar}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
        registrar(r)

print(f"\n[LEI 1] Concluído. Total acumulado: {len(RESULTADOS)} estratégias testadas")

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCO 2: TERMODINÂMICA - TEMPERATURA, ENTROPIA, PRESSÃO
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "─"*70)
print("[LEI 2] TERMODINÂMICA: Temperatura, Entropia, Pressão, Equilíbrio")
print("─"*70)

for tf_nome, df in [('5m', df_5m), ('15m', df_15m), ('30m', df_30m)]:
    df = df.copy()

    # ── Temperatura do Mercado = Volatilidade realizada ──
    # "Temperatura = energia cinética média das partículas"
    df['temp'] = df['close'].pct_change().rolling(20).std() * np.sqrt(20)
    df['temp_ma'] = df['temp'].rolling(50).mean()
    df['temp_crescendo'] = df['temp'] > df['temp'].shift(1)

    # ── Entropia de Shannon adaptada ao mercado ──
    # "Sistemas tendem ao máximo de entropia (desordem)"
    def entropia_rolante(serie, win=20):
        def calc_entropia(x):
            hist, _ = np.histogram(x, bins=5, density=True)
            hist = hist[hist > 0]
            return -np.sum(hist * np.log(hist + 1e-10))
        return serie.rolling(win).apply(calc_entropia, raw=True)

    df['entropia'] = entropia_rolante(df['close'].pct_change(), win=20)
    df['entropia_ma'] = df['entropia'].rolling(30).mean()

    # ── Pressão de Vapor = Volume / Amplitude de Bollinger ──
    # "Pressão = força por unidade de área"
    df['velocity'] = df['close'].pct_change()
    df['bb_std'] = df['close'].rolling(20).std()
    df['bb_mean'] = df['close'].rolling(20).mean()
    df['amplitude_bb'] = 4 * df['bb_std']
    df['pressao'] = df['volume'] / (df['amplitude_bb'] / df['close'] + 1e-6)
    df['pressao_norm'] = df['pressao'] / df['pressao'].rolling(100).mean()

    # Temperatura baixa → mercado frio → tendência está começando
    for limiar_temp in [0.7, 0.8, 0.9, 1.1]:
        ent_l = (df['temp'] < df['temp_ma'] * limiar_temp) & (df['velocity'] > 0) & df['temp_crescendo']
        ext_l = df['temp'] > df['temp_ma'] * 1.5
        r = rodar_backtest(f"Termod_TempBaixa_{tf_nome}_L{limiar_temp}", df, ent_l, ext_l, freq_candle=tf_nome.replace('m','T').replace('h','H'))
        registrar(r)

    # Alta pressão + direção = explosão de movimento
    for p_limiar in [1.5, 2.0, 2.5, 3.0]:
        ent_l = (df['pressao_norm'] > p_limiar) & (df['velocity'] > 0)
        ext_l = df['pressao_norm'] < 1.0
        ent_s = (df['pressao_norm'] > p_limiar) & (df['velocity'] < 0)
        ext_s = df['pressao_norm'] < 1.0
        r = rodar_backtest(f"Termod_AltaPressao_{tf_nome}_P{p_limiar}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
        registrar(r)

    # Entropia baixa → mercado ordenado → seguir direção
    for e_limiar in [0.5, 0.6, 0.7, 0.8]:
        ent_l = (df['entropia'] < df['entropia_ma'] * e_limiar) & (df['velocity'] > 0)
        ext_l = df['entropia'] > df['entropia_ma']
        ent_s = (df['entropia'] < df['entropia_ma'] * e_limiar) & (df['velocity'] < 0)
        ext_s = df['entropia'] > df['entropia_ma']
        r = rodar_backtest(f"Termod_BaixaEntropia_{tf_nome}_E{e_limiar}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
        registrar(r)

    # Equilíbrio Térmico: mean reversion após temperatura extrema
    temp_zscore = (df['temp'] - df['temp'].rolling(100).mean()) / (df['temp'].rolling(100).std() + 1e-10)
    for z in [1.5, 2.0, 2.5]:
        ent_l = (temp_zscore > z) & (df['velocity'] > 0)  # Mercado quente em alta → continua
        ext_l = temp_zscore < 0
        ent_s = (temp_zscore > z) & (df['velocity'] < 0)
        ext_s = temp_zscore < 0
        r = rodar_backtest(f"Termod_EquilTerm_{tf_nome}_z{z}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
        registrar(r)

print(f"\n[LEI 2] Concluído. Total acumulado: {len(RESULTADOS)} estratégias testadas")

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCO 3: MECÂNICA DE ONDAS - RESSONÂNCIA, DOPPLER, INTERFERÊNCIA
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "─"*70)
print("[LEI 3] MECÂNICA DE ONDAS: Ressonância, Doppler, Interferência")
print("─"*70)

for tf_nome, df in [('5m', df_5m), ('15m', df_15m), ('30m', df_30m)]:
    df = df.copy()
    df['velocity'] = df['close'].pct_change()
    df['returns'] = df['close'].pct_change()

    # ── Frequência Natural de Oscilação ──
    # "Todo sistema físico tem frequência de ressonância"
    # Detectar cruzamentos de média → frequência de oscilação
    for win_rapida, win_lenta in [(5,20),(8,21),(10,30),(12,26),(5,34),(3,10),(20,50)]:
        ma_r = df['close'].rolling(win_rapida).mean()
        ma_l = df['close'].rolling(win_lenta).mean()
        # Cruzamento de médias = mudança de fase da onda
        cross_up = (ma_r > ma_l) & (ma_r.shift(1) <= ma_l.shift(1))
        cross_dn = (ma_r < ma_l) & (ma_r.shift(1) >= ma_l.shift(1))
        # Entrada na direção do cruzamento + confirmação de momentum
        ent_l = cross_up & (df['velocity'] > 0)
        ext_l = cross_dn
        ent_s = cross_dn & (df['velocity'] < 0)
        ext_s = cross_up
        r = rodar_backtest(f"Onda_Ressonancia_{tf_nome}_MA{win_rapida}x{win_lenta}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
        registrar(r)

    # ── Efeito Doppler: frequência de cruzamentos acima/abaixo da VWAP ──
    # "Frequência aumenta quando a fonte se aproxima"
    df['vwap'] = (df['close'] * df['volume']).rolling(20).sum() / df['volume'].rolling(20).sum()
    df['acima_vwap'] = df['close'] > df['vwap']
    # Frequência Doppler = mudanças de lado
    df['doppler'] = df['acima_vwap'].astype(int).diff().abs().rolling(20).sum()
    df['doppler_ma'] = df['doppler'].rolling(50).mean()

    for d_limiar in [3, 5, 7, 10]:
        # Alta frequência de cruzamentos → zona de equilíbrio, aguarda rompimento
        # Baixa frequência → tendência estabelecida → entrar na direção
        ent_l = (df['doppler'] < d_limiar) & df['acima_vwap'] & (df['velocity'] > 0)
        ext_l = ~df['acima_vwap']
        ent_s = (df['doppler'] < d_limiar) & ~df['acima_vwap'] & (df['velocity'] < 0)
        ext_s = df['acima_vwap']
        r = rodar_backtest(f"Onda_Doppler_{tf_nome}_D{d_limiar}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
        registrar(r)

    # ── Interferência Construtiva: múltiplos sinais alinhados ──
    # "Ondas em fase se somam (amplitude maior)"
    df['ma5']  = df['close'].rolling(5).mean()
    df['ma10'] = df['close'].rolling(10).mean()
    df['ma20'] = df['close'].rolling(20).mean()
    df['ma50'] = df['close'].rolling(50).mean()
    df['acc']  = df['velocity'].diff()

    # Interferência construtiva LONG: todos alinhados para cima
    ent_l = (df['close'] > df['ma5']) & (df['ma5'] > df['ma10']) & (df['ma10'] > df['ma20']) & (df['acc'] > 0)
    ext_l = df['close'] < df['ma20']
    ent_s = (df['close'] < df['ma5']) & (df['ma5'] < df['ma10']) & (df['ma10'] < df['ma20']) & (df['acc'] < 0)
    ext_s = df['close'] > df['ma20']
    r = rodar_backtest(f"Onda_Interferencia_{tf_nome}_3MA", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
    registrar(r)

    # ── Amplitude de Onda: ATR normalizado ──
    df['tr'] = np.maximum(df['high']-df['low'], np.maximum(abs(df['high']-df['close'].shift(1)), abs(df['low']-df['close'].shift(1))))
    df['atr'] = df['tr'].rolling(14).mean()
    df['atr_norm'] = df['atr'] / df['close']
    df['atr_ma'] = df['atr_norm'].rolling(50).mean()

    for a_limiar in [0.8, 1.0, 1.2, 1.5, 2.0]:
        # ATR acima da média = onda grande = seguir a direção
        ent_l = (df['atr_norm'] > df['atr_ma'] * a_limiar) & (df['velocity'] > 0)
        ext_l = (df['atr_norm'] < df['atr_ma']) | (df['velocity'] < 0)
        ent_s = (df['atr_norm'] > df['atr_ma'] * a_limiar) & (df['velocity'] < 0)
        ext_s = (df['atr_norm'] < df['atr_ma']) | (df['velocity'] > 0)
        r = rodar_backtest(f"Onda_Amplitude_ATR_{tf_nome}_A{a_limiar}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
        registrar(r)

print(f"\n[LEI 3] Concluído. Total acumulado: {len(RESULTADOS)} estratégias testadas")

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCO 4: MECÂNICA DOS FLUIDOS - TURBULÊNCIA, VISCOSIDADE, FLUXO
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "─"*70)
print("[LEI 4] MECÂNICA DOS FLUIDOS: Turbulência, Viscosidade, Fluxo Laminar")
print("─"*70)

for tf_nome, df in [('5m', df_5m), ('15m', df_15m), ('30m', df_30m)]:
    df = df.copy()
    df['velocity'] = df['close'].pct_change()
    df['returns'] = df['velocity']

    # ── Número de Reynolds: laminar vs turbulento ──
    # Re = ρvL/μ → no mercado: momento / viscosidade
    # Viscosidade = resistência ao movimento = spread do preço (High-Low)/Close
    df['viscosidade'] = (df['high'] - df['low']) / df['close']
    df['visc_ma'] = df['viscosidade'].rolling(20).mean()
    df['vel_abs'] = df['velocity'].abs()
    df['reynolds'] = df['vel_abs'] / (df['visc_ma'] + 1e-10)
    df['reynolds_ma'] = df['reynolds'].rolling(30).mean()

    # Reynolds alto = fluxo turbulento = volatilidade alta → seguir momento
    # Reynolds baixo = fluxo laminar = movimento suave → trend mais limpo
    for re_limiar in [1.0, 1.5, 2.0, 3.0]:
        # Laminar (baixa turbulência) + direção = movimento limpo
        ent_l = (df['reynolds'] < df['reynolds_ma'] * re_limiar) & (df['velocity'] > 0)
        ext_l = df['velocity'] < 0
        ent_s = (df['reynolds'] < df['reynolds_ma'] * re_limiar) & (df['velocity'] < 0)
        ext_s = df['velocity'] > 0
        r = rodar_backtest(f"Fluido_Laminar_{tf_nome}_Re{re_limiar}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
        registrar(r)

    # ── Turbulência: desvio da velocidade em relação à média ──
    vel_ma = df['velocity'].rolling(20).mean()
    vel_std = df['velocity'].rolling(20).std()
    df['turbulencia'] = df['velocity'].rolling(10).std() / (vel_std + 1e-10)

    for t_limiar in [0.5, 0.7, 0.8, 1.0, 1.2]:
        # Baixa turbulência + direção = fluxo organizado → entrar
        ent_l = (df['turbulencia'] < t_limiar) & (df['velocity'] > 0)
        ext_l = df['turbulencia'] > 1.5
        ent_s = (df['turbulencia'] < t_limiar) & (df['velocity'] < 0)
        ext_s = df['turbulencia'] > 1.5
        r = rodar_backtest(f"Fluido_Turbulencia_{tf_nome}_T{t_limiar}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
        registrar(r)

    # ── Fluxo: Conservação da Massa = Volume consistente ──
    # "O que entra = o que sai em fluxo contínuo"
    df['vol_ma'] = df['volume'].rolling(20).mean()
    df['vol_std'] = df['volume'].rolling(20).std()
    df['vol_zscore'] = (df['volume'] - df['vol_ma']) / (df['vol_std'] + 1e-10)

    for vz in [0.5, 1.0, 1.5, 2.0]:
        # Volume acima da média + direção → fluxo real
        ent_l = (df['vol_zscore'] > vz) & (df['velocity'] > 0)
        ext_l = df['vol_zscore'] < 0
        ent_s = (df['vol_zscore'] > vz) & (df['velocity'] < 0)
        ext_s = df['vol_zscore'] < 0
        r = rodar_backtest(f"Fluido_Fluxo_Vol_{tf_nome}_Vz{vz}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
        registrar(r)

print(f"\n[LEI 4] Concluído. Total acumulado: {len(RESULTADOS)} estratégias testadas")

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCO 5: GRAVITAÇÃO - CAMPO, ATRAÇÃO, ÓRBITA
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "─"*70)
print("[LEI 5] GRAVITAÇÃO: Campo Gravitacional, VWAP como Centro de Massa")
print("─"*70)

for tf_nome, df in [('5m', df_5m), ('15m', df_15m), ('30m', df_30m)]:
    df = df.copy()
    df['velocity'] = df['close'].pct_change()

    # ── VWAP como Centro de Massa Gravitacional ──
    # "O preço orbita em torno do centro de massa (VWAP)"
    for win in [20, 50, 100, 200]:
        vwap = (df['close'] * df['volume']).rolling(win).sum() / df['volume'].rolling(win).sum()
        # Distância gravitacional ao centro
        df['dist_grav'] = (df['close'] - vwap) / vwap
        df['dist_grav_abs'] = df['dist_grav'].abs()
        dist_ma = df['dist_grav_abs'].rolling(win).mean()

        # Órbita: quando distância é muito grande → força gravitacional traz de volta (MR)
        for fator in [1.5, 2.0, 2.5, 3.0]:
            ent_l = (df['dist_grav'] < -dist_ma * fator)  # Muito abaixo → compra (mean reversion)
            ext_l = df['close'] > vwap
            ent_s = (df['dist_grav'] > dist_ma * fator)   # Muito acima → vende (mean reversion)
            ext_s = df['close'] < vwap
            r = rodar_backtest(f"Grav_Orbita_{tf_nome}_VWAP{win}_F{fator}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
            registrar(r)

        # Momento gravitacional: quando se afasta com aceleração = fuga orbital
        acc = df['velocity'].diff()
        ent_l = (df['dist_grav'] > 0) & (df['velocity'] > 0) & (acc > 0)  # Fuga para cima
        ext_l = df['close'] < vwap
        ent_s = (df['dist_grav'] < 0) & (df['velocity'] < 0) & (acc < 0)  # Fuga para baixo
        ext_s = df['close'] > vwap
        r = rodar_backtest(f"Grav_FugaOrbital_{tf_nome}_VWAP{win}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
        registrar(r)

    # ── Potencial Gravitacional = Distância acumulada da média ──
    # "Energia potencial gravitacional = mgh"
    ma20 = df['close'].rolling(20).mean()
    std20 = df['close'].rolling(20).std()
    df['z_score_preco'] = (df['close'] - ma20) / (std20 + 1e-10)

    for z in [0.5, 1.0, 1.5, 2.0]:
        # Z-score baixo = próximo do equilíbrio, potencial para subir
        ent_l = (df['z_score_preco'] > z) & (df['velocity'] > 0)   # Rompimento acima do equilíbrio
        ext_l = df['z_score_preco'] < 0
        ent_s = (df['z_score_preco'] < -z) & (df['velocity'] < 0)  # Rompimento abaixo
        ext_s = df['z_score_preco'] > 0
        r = rodar_backtest(f"Grav_PotencialZ_{tf_nome}_z{z}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
        registrar(r)

print(f"\n[LEI 5] Concluído. Total acumulado: {len(RESULTADOS)} estratégias testadas")

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCO 6: ELETROMAGNETISMO - CAMPO, POLARIDADE, INDUÇÃO
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "─"*70)
print("[LEI 6] ELETROMAGNETISMO: Campo, Polaridade, Lei de Faraday")
print("─"*70)

for tf_nome, df in [('5m', df_5m), ('15m', df_15m), ('30m', df_30m)]:
    df = df.copy()
    df['velocity'] = df['close'].pct_change()
    df['acc'] = df['velocity'].diff()

    # ── Campo Eletromagnético: RSI como campo ──
    # RSI = medida de "carga elétrica" do mercado
    def calc_rsi(serie, periodo=14):
        delta = serie.diff()
        ganho = delta.clip(lower=0).rolling(periodo).mean()
        perda = (-delta.clip(upper=0)).rolling(periodo).mean()
        rs = ganho / (perda + 1e-10)
        return 100 - 100/(1+rs)

    df['rsi'] = calc_rsi(df['close'], 14)
    df['rsi_fast'] = calc_rsi(df['close'], 7)
    df['rsi_slow'] = calc_rsi(df['close'], 21)

    # Campo polarizado: RSI em extremos = campo saturado → inversão
    for sup, inf in [(70,30),(65,35),(75,25),(80,20)]:
        # Saída de saturação (Faraday: variação do campo gera força)
        saiu_sobrevenda = (df['rsi'] > inf) & (df['rsi'].shift(1) <= inf)
        saiu_sobrecompra = (df['rsi'] < sup) & (df['rsi'].shift(1) >= sup)
        ent_l = saiu_sobrevenda
        ext_l = saiu_sobrecompra | (df['rsi'] > sup)
        ent_s = saiu_sobrecompra
        ext_s = saiu_sobrevenda | (df['rsi'] < inf)
        r = rodar_backtest(f"EM_RSI_Faraday_{tf_nome}_{sup}_{inf}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
        registrar(r)

    # RSI cruzamento (interferência de campos)
    rsi_cross_up = (df['rsi_fast'] > df['rsi_slow']) & (df['rsi_fast'].shift(1) <= df['rsi_slow'].shift(1))
    rsi_cross_dn = (df['rsi_fast'] < df['rsi_slow']) & (df['rsi_fast'].shift(1) >= df['rsi_slow'].shift(1))
    ent_l = rsi_cross_up & (df['rsi_fast'] > 50)
    ext_l = rsi_cross_dn
    ent_s = rsi_cross_dn & (df['rsi_fast'] < 50)
    ext_s = rsi_cross_up
    r = rodar_backtest(f"EM_RSI_CrossCampo_{tf_nome}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
    registrar(r)

    # ── Lei de Ampère: Corrente elétrica = fluxo de cargas ──
    # Volume = corrente elétrica, direção = polaridade
    df['corrente'] = df['volume'] * np.sign(df['velocity'])  # Volume com sinal direcional
    df['corrente_ma'] = df['corrente'].rolling(20).mean()
    df['corrente_acum'] = df['corrente'].rolling(50).sum()   # Corrente acumulada

    for c_limiar in [0.3, 0.5, 0.8, 1.0]:
        corr_norm = df['corrente_ma'] / df['volume'].rolling(20).mean()
        ent_l = corr_norm > c_limiar
        ext_l = corr_norm < 0
        ent_s = corr_norm < -c_limiar
        ext_s = corr_norm > 0
        r = rodar_backtest(f"EM_Ampere_Corrente_{tf_nome}_C{c_limiar}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
        registrar(r)

    # ── MACD como campo eletromagnético (diferença de potencial) ──
    ema12 = df['close'].ewm(span=12).mean()
    ema26 = df['close'].ewm(span=26).mean()
    df['macd'] = ema12 - ema26
    df['sinal'] = df['macd'].ewm(span=9).mean()
    df['hist_macd'] = df['macd'] - df['sinal']

    # Cruzamento MACD (indução eletromagnética)
    macd_cross_up = (df['macd'] > df['sinal']) & (df['macd'].shift(1) <= df['sinal'].shift(1))
    macd_cross_dn = (df['macd'] < df['sinal']) & (df['macd'].shift(1) >= df['sinal'].shift(1))
    ent_l = macd_cross_up
    ext_l = macd_cross_dn
    ent_s = macd_cross_dn
    ext_s = macd_cross_up
    r = rodar_backtest(f"EM_MACD_Inducao_{tf_nome}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
    registrar(r)

    # Histograma MACD (variação do campo)
    hist_acc = df['hist_macd'].diff()
    for h_limiar in [0, 0.0001, 0.0005]:
        ent_l = (df['hist_macd'] > h_limiar) & (hist_acc > 0)
        ext_l = (df['hist_macd'] < 0) | (hist_acc < 0)
        ent_s = (df['hist_macd'] < -h_limiar) & (hist_acc < 0)
        ext_s = (df['hist_macd'] > 0) | (hist_acc > 0)
        r = rodar_backtest(f"EM_MACD_HistAcc_{tf_nome}_H{h_limiar}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
        registrar(r)

print(f"\n[LEI 6] Concluído. Total acumulado: {len(RESULTADOS)} estratégias testadas")

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCO 7: MULTI-TIMEFRAME PHYSICS (ÂNCORA + EXECUÇÃO)
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "─"*70)
print("[LEI 7] FÍSICA MULTI-TIMEFRAME: Âncora Macro + Execução Micro")
print("─"*70)

def sincronizar(df_ancora, df_exec):
    return df_ancora.reindex(df_exec.index, method='ffill')

# Combinar timeframes: âncora define direção, micro executa
combos = [
    ('1h', df_1h, '5m', df_5m),
    ('1h', df_1h, '15m', df_15m),
    ('30m', df_30m, '5m', df_5m),
    ('15m', df_15m, '5m', df_5m),
]

for tf_anc, df_anc, tf_exc, df_exc in combos:
    df_e = df_exc.copy()
    df_a = df_anc.copy()

    # Calcular física na âncora
    df_a['velocity'] = df_a['close'].pct_change()
    df_a['acc'] = df_a['velocity'].diff()
    df_a['ma20'] = df_a['close'].rolling(20).mean()
    df_a['std20'] = df_a['close'].rolling(20).std()
    df_a['vel_ma'] = df_a['velocity'].rolling(10).mean()

    # Calcular física na execução
    df_e['velocity'] = df_e['close'].pct_change()
    df_e['acc'] = df_e['velocity'].diff()
    df_e['ma5'] = df_e['close'].rolling(5).mean()
    df_e['ma20'] = df_e['close'].rolling(20).mean()

    # Sincronizar âncora na execução
    anc = sincronizar(df_a, df_e)

    # ── Alinhamento de campos: âncora + micro na mesma direção ──
    for sen in [0.3, 0.5, 0.7, 1.0]:
        ent_l = (anc['velocity'] > sen/1000) & (df_e['velocity'] > 0) & (df_e['acc'] > 0)
        ext_l = df_e['close'] < anc['ma20']
        ent_s = (anc['velocity'] < -sen/1000) & (df_e['velocity'] < 0) & (df_e['acc'] < 0)
        ext_s = df_e['close'] > anc['ma20']
        r = rodar_backtest(f"MTF_Alinhamento_{tf_anc}_{tf_exc}_S{sen}", df_e, ent_l, ext_l, ent_s, ext_s, tf_exc.replace('m','T').replace('h','H'))
        registrar(r)

    # ── Divergência de fases: âncora em tendência, micro em retração ──
    ent_l = (anc['velocity'] > 0) & (df_e['velocity'] < 0) & (df_e['close'] > anc['ma20'])  # Retração em uptrend
    ext_l = df_e['acc'] < 0
    ent_s = (anc['velocity'] < 0) & (df_e['velocity'] > 0) & (df_e['close'] < anc['ma20'])  # Rally em downtrend
    ext_s = df_e['acc'] > 0
    r = rodar_backtest(f"MTF_Divergencia_{tf_anc}_{tf_exc}", df_e, ent_l, ext_l, ent_s, ext_s, tf_exc.replace('m','T').replace('h','H'))
    registrar(r)

    # ── Rompimento de Sigma com confirmação multi-timeframe (Titã V6 HF) ──
    for sig in [0.3, 0.5, 0.7, 1.0, 1.5]:
        barr_sup = anc['ma20'] + sig * anc['std20']
        barr_inf = anc['ma20'] - sig * anc['std20']
        ent_l = (df_e['close'] > barr_sup) & (anc['velocity'] > 0) & (df_e['acc'] > 0)
        ext_l = df_e['close'] < anc['ma20']
        ent_s = (df_e['close'] < barr_inf) & (anc['velocity'] < 0) & (df_e['acc'] < 0)
        ext_s = df_e['close'] > anc['ma20']
        r = rodar_backtest(f"MTF_TitaHF_{tf_anc}_{tf_exc}_Sig{sig}", df_e, ent_l, ext_l, ent_s, ext_s, tf_exc.replace('m','T').replace('h','H'))
        registrar(r)

print(f"\n[LEI 7] Concluído. Total acumulado: {len(RESULTADOS)} estratégias testadas")

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCO 8: FÍSICA COMBINADA - LEIS COMPÓSITAS
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "─"*70)
print("[LEI 8] FÍSICA COMBINADA: Sistemas Compostos de Leis Múltiplas")
print("─"*70)

for tf_nome, df in [('5m', df_5m), ('15m', df_15m)]:
    df = df.copy()
    df['velocity'] = df['close'].pct_change()
    df['acc'] = df['velocity'].diff()
    df['jerk'] = df['acc'].diff()

    # Indicadores base
    df['ma5']  = df['close'].rolling(5).mean()
    df['ma20'] = df['close'].rolling(20).mean()
    df['ma50'] = df['close'].rolling(50).mean()
    df['std20'] = df['close'].rolling(20).std()
    df['vwap'] = (df['close'] * df['volume']).rolling(20).sum() / df['volume'].rolling(20).sum()
    df['atr'] = df['high'].subtract(df['low']).rolling(14).mean()

    # RSI
    delta = df['close'].diff()
    ganho = delta.clip(lower=0).rolling(14).mean()
    perda = (-delta.clip(upper=0)).rolling(14).mean()
    df['rsi'] = 100 - 100/(1+ganho/(perda+1e-10))

    # Volume zscore
    df['vol_z'] = (df['volume'] - df['volume'].rolling(20).mean()) / (df['volume'].rolling(20).std() + 1e-10)

    # Força (Newton 2)
    df['forca'] = df['vol_z'] * df['acc']

    # ── Sistema 1: Gravidade + Inércia + Pressão ──
    # VWAP como âncora gravitacional + momentum + volume alto
    for v_z in [0.5, 1.0, 1.5]:
        ent_l = (df['close'] > df['vwap']) & (df['velocity'] > 0) & (df['acc'] > 0) & (df['vol_z'] > v_z)
        ext_l = df['close'] < df['vwap']
        ent_s = (df['close'] < df['vwap']) & (df['velocity'] < 0) & (df['acc'] < 0) & (df['vol_z'] > v_z)
        ext_s = df['close'] > df['vwap']
        r = rodar_backtest(f"Comp_GravInercPres_{tf_nome}_Vz{v_z}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
        registrar(r)

    # ── Sistema 2: Newton 2 (Força) + RSI (Campo EM) ──
    for rsi_n, rsi_sup in [(45,55),(40,60),(35,65)]:
        ent_l = (df['forca'] > 0) & (df['rsi'] > rsi_n) & (df['rsi'] < rsi_sup) & (df['velocity'] > 0)
        ext_l = (df['forca'] < 0) | (df['rsi'] > 70)
        ent_s = (df['forca'] < 0) & (df['rsi'] > rsi_n) & (df['rsi'] < rsi_sup) & (df['velocity'] < 0)
        ext_s = (df['forca'] > 0) | (df['rsi'] < 30)
        r = rodar_backtest(f"Comp_ForcaRSI_{tf_nome}_{rsi_n}_{rsi_sup}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
        registrar(r)

    # ── Sistema 3: Jerk (variação da aceleração) + direção ──
    # "Taxa de variação da aceleração = ação de força nova"
    for j_limiar in [0.0001, 0.0005, 0.001, 0.002]:
        ent_l = (df['jerk'] > j_limiar) & (df['velocity'] > 0)
        ext_l = df['jerk'] < 0
        ent_s = (df['jerk'] < -j_limiar) & (df['velocity'] < 0)
        ext_s = df['jerk'] > 0
        r = rodar_backtest(f"Comp_Jerk_{tf_nome}_J{j_limiar}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
        registrar(r)

    # ── Sistema 4: Energia Cinética + Energia Potencial ──
    # Ec = 0.5 * m * v^2 | Ep = m * g * h (distância da média)
    df['ec'] = 0.5 * df['vol_z'].clip(lower=0) * df['velocity']**2
    df['ep'] = abs(df['close'] - df['ma20']) / df['ma20']
    df['energia_total'] = df['ec'] + df['ep']
    df['energia_ma'] = df['energia_total'].rolling(30).mean()

    for e_lim in [1.2, 1.5, 2.0, 2.5]:
        ent_l = (df['energia_total'] > df['energia_ma'] * e_lim) & (df['velocity'] > 0)
        ext_l = df['energia_total'] < df['energia_ma']
        ent_s = (df['energia_total'] > df['energia_ma'] * e_lim) & (df['velocity'] < 0)
        ext_s = df['energia_total'] < df['energia_ma']
        r = rodar_backtest(f"Comp_Energia_{tf_nome}_E{e_lim}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
        registrar(r)

    # ── Sistema 5: Torque (τ = r × F) ──
    # τ = distância_da_VWAP × força_direcional
    df['dist_vwap'] = (df['close'] - df['vwap']) / df['vwap']
    df['torque'] = df['dist_vwap'] * df['acc']
    df['torque_ma'] = df['torque'].rolling(20).mean()

    for t_lim in [0.0001, 0.0005, 0.001, 0.002]:
        ent_l = df['torque'] > t_lim
        ext_l = df['torque'] < 0
        ent_s = df['torque'] < -t_lim
        ext_s = df['torque'] > 0
        r = rodar_backtest(f"Comp_Torque_{tf_nome}_T{t_lim}", df, ent_l, ext_l, ent_s, ext_s, tf_nome.replace('m','T').replace('h','H'))
        registrar(r)

print(f"\n[LEI 8] Concluído. Total acumulado: {len(RESULTADOS)} estratégias testadas")

# ═══════════════════════════════════════════════════════════════════════════════
# RELATÓRIO FINAL
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "="*70)
print("RELATÓRIO FINAL - ESTRATÉGIAS QUE ATENDEM TODOS OS CRITÉRIOS HF")
print(f"Critérios: >= {MIN_TRADES} trades totais (2/dia) | WR >= {MIN_WIN_RATE*100}% | PF >= {MIN_PF}")
print("="*70)

df_res = pd.DataFrame(RESULTADOS)
if len(df_res) == 0:
    print("Nenhuma estratégia encontrada.")
else:
    # Filtrar candidatas
    candidatas = df_res[
        (df_res['trades'] >= MIN_TRADES) &
        (df_res['win_rate'] >= MIN_WIN_RATE*100) &
        (df_res['profit_factor'] >= MIN_PF)
    ].sort_values('profit_factor', ascending=False)

    print(f"\nTotal testadas: {len(df_res)}")
    print(f"Candidatas HF aprovadas: {len(candidatas)}")

    if len(candidatas) > 0:
        print("\n TOP 20 ESTRATÉGIAS HF:")
        print("-"*120)
        print(f"{'#':<3} {'Nome':<55} {'Trades':>7} {'T/dia':>6} {'WR%':>6} {'PF':>7} {'Ret%':>10} {'Sharpe':>7} {'DD%':>7}")
        print("-"*120)
        for i, (_, row) in enumerate(candidatas.head(20).iterrows(), 1):
            print(f"{i:<3} {row['nome']:<55} {row['trades']:>7} {row['trades_dia']:>6.1f} {row['win_rate']:>6.1f} {row['profit_factor']:>7.3f} {row['retorno_pct']:>10.1f} {row['sharpe']:>7.3f} {row['max_dd']:>7.1f}")

        # Salvar resultados completos
        df_res.sort_values('profit_factor', ascending=False).to_csv('/root/resultados_fisica_hf.csv', index=False)
        candidatas.to_csv('/root/candidatas_hf_aprovadas.csv', index=False)
        print(f"\nResultados salvos em:")
        print("  /root/resultados_fisica_hf.csv  (todas as {len(df_res)} estratégias)")
        print(f"  /root/candidatas_hf_aprovadas.csv  ({len(candidatas)} aprovadas)")

        # Melhor estratégia detalhada
        melhor = candidatas.iloc[0]
        print(f"\n{'='*70}")
        print(f"MELHOR ESTRATÉGIA: {melhor['nome']}")
        print(f"  Trades totais  : {melhor['trades']:,}")
        print(f"  Trades/dia     : {melhor['trades_dia']:.2f}")
        print(f"  Win Rate       : {melhor['win_rate']:.1f}%")
        print(f"  Profit Factor  : {melhor['profit_factor']:.3f}")
        print(f"  Retorno Total  : {melhor['retorno_pct']:.1f}%")
        print(f"  Sharpe Ratio   : {melhor['sharpe']:.3f}")
        print(f"  Max Drawdown   : {melhor['max_dd']:.1f}%")
        print(f"{'='*70}")
    else:
        print("\nNenhuma estratégia atingiu TODOS os critérios HF.")
        print("\nTop 20 melhores por Profit Factor (sem filtro):")
        top = df_res.sort_values('profit_factor', ascending=False).head(20)
        print(top[['nome','trades','trades_dia','win_rate','profit_factor','retorno_pct','sharpe','max_dd']].to_string())

print("\nBusca exaustiva concluída.")
