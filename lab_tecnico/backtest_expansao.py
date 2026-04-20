"""
BACKTEST EXPANSÃO — Cruzamento Mágico em todos os ativos disponíveis
Usa a melhor config encontrada no otimizador (BTCD real)
"""
import pandas as pd
import numpy as np
import vectorbt as vbt
import warnings, os
warnings.filterwarnings('ignore')

# ── Config otimizada validada (analise_anual.py + walkforward) ────────────────
# EMA 3/13 | ADX 15 | RSI 65/35 | ST ATR5×2.5 | BTCD 3/10 | FR peso=1.5 thr=0.1
EMA_SHORT     = 3
EMA_LONG      = 13
ADX_LEN       = 14
DI_LEN        = 10
ADX_THRESH    = 15
RSI_PERIOD    = 14
RSI_OB        = 65
RSI_OS        = 35
BTC_ATR_P     = 5
BTC_ATR_MULT  = 2.5
BTCD_EMA_S    = 3
BTCD_EMA_L    = 10
MISALIGN      = False
USE_FR        = True
FR_PESO       = 1.5
FR_THRESH     = 0.1
CAPITAL       = 10_000
TAXA          = 0.0005
START         = '2020-01-01'
END           = '2026-04-20'
DATA_DIR      = '/root/lab_tecnico/data/ohlcv'
OUT_DIR       = '/root/lab_tecnico/resultados'

TODOS_ATIVOS = [
    # Já testados
    ('BTC_USDT',  'BTC_USDT_30m.parquet'),
    ('ETH_USDT',  'ETH_USDT_30m.parquet'),
    ('SOL_USDT',  'SOL_USDT_30m.parquet'),
    ('BNB_USDT',  'BNB_USDT_30m.parquet'),
    ('XRP_USDT',  'XRP_USDT_30m.parquet'),
    ('ADA_USDT',  'ADA_USDT_30m.parquet'),
    ('LINK_USDT', 'LINK_USDT_30m.parquet'),
    ('DOGE_USDT', 'DOGE_USDT_30m.parquet'),
    ('LTC_USDT',  'LTC_USDT_30m.parquet'),
    ('DOT_USDT',  'DOT_USDT_30m.parquet'),
    ('BCH_USDT',  'BCH_USDT_30m.parquet'),
    # Novos
    ('AVAX_USDT', 'AVAX_USDT_30m.parquet'),
    ('ATOM_USDT', 'ATOM_USDT_30m.parquet'),
    ('NEAR_USDT', 'NEAR_USDT_30m.parquet'),
    ('OP_USDT',   'OP_USDT_30m.parquet'),
    ('ARB_USDT',  'ARB_USDT_30m.parquet'),
    ('MATIC_USDT','MATIC_USDT_30m.parquet'),
    ('FIL_USDT',  'FIL_USDT_30m.parquet'),
    ('UNI_USDT',  'UNI_USDT_30m.parquet'),
    ('AAVE_USDT', 'AAVE_USDT_30m.parquet'),
    ('INJ_USDT',  'INJ_USDT_30m.parquet'),
    ('TRX_USDT',  'TRX_USDT_30m.parquet'),
    ('ETC_USDT',  'ETC_USDT_30m.parquet'),
    ('APT_USDT',  'APT_USDT_30m.parquet'),
    ('SUI_USDT',  'SUI_USDT_30m.parquet'),
    ('TIA_USDT',  'TIA_USDT_30m.parquet'),
    ('WLD_USDT',  'WLD_USDT_30m.parquet'),
    ('SEI_USDT',  'SEI_USDT_30m.parquet'),
    ('JTO_USDT',  'JTO_USDT_30m.parquet'),
    ('PYTH_USDT', 'PYTH_USDT_30m.parquet'),
    ('STRK_USDT', 'STRK_USDT_30m.parquet'),
    ('TON_USDT',  'TON_USDT_30m.parquet'),
    ('STX_USDT',  'STX_USDT_30m.parquet'),
    ('RUNE_USDT', 'RUNE_USDT_30m.parquet'),
    ('FET_USDT',  'FET_USDT_30m.parquet'),
    ('IMX_USDT',  'IMX_USDT_30m.parquet'),
]

# ── Indicadores ────────────────────────────────────────────────────────────────
def rma(s, p):     return s.ewm(alpha=1/p, adjust=False).mean()
def ema(s, p):     return s.ewm(span=p, adjust=False).mean()
def rsi(c, p=14):
    d = c.diff()
    return 100 - 100/(1 + rma(d.clip(lower=0),p) / rma((-d).clip(lower=0),p).replace(0,np.nan))

def atr(df, p=14):
    h,l,c = df['high'],df['low'],df['close']
    tr = pd.concat([(h-l),(h-c.shift()).abs(),(l-c.shift()).abs()],axis=1).max(axis=1)
    return rma(tr, p)

def supertrend(df, mult=2.0, p=10):
    a = atr(df, p)
    hl2 = (df['high']+df['low'])/2
    bu,bl = (hl2+mult*a).values,(hl2-mult*a).values
    cls = df['close'].values
    n = len(cls)
    fu,fl = np.full(n,np.nan),np.full(n,np.nan)
    dire,st = np.zeros(n,dtype=int),np.full(n,np.nan)
    for i in range(1,n):
        fu[i] = bu[i] if (np.isnan(fu[i-1]) or bu[i]<fu[i-1] or cls[i-1]>fu[i-1]) else fu[i-1]
        fl[i] = bl[i] if (np.isnan(fl[i-1]) or bl[i]>fl[i-1] or cls[i-1]<fl[i-1]) else fl[i-1]
        prev = dire[i-1] if dire[i-1]!=0 else -1
        if np.isnan(st[i-1]): dire[i]=-1
        elif prev==1: dire[i]=-1 if cls[i]>fu[i] else 1
        else: dire[i]=1 if cls[i]<fl[i] else -1
        st[i]=fl[i] if dire[i]==-1 else fu[i]
    return pd.Series(dire, index=df.index)

def adx(df, di=10, adx_p=14):
    h,l = df['high'],df['low']
    up,dn = h.diff(),l.shift(1)-l
    pdm = up.where((up>dn)&(up>0),0.0)
    mdm = dn.where((dn>up)&(dn>0),0.0)
    a_  = atr(df,di)
    pdi = 100*rma(pdm,di)/a_.replace(0,np.nan)
    mdi = 100*rma(mdm,di)/a_.replace(0,np.nan)
    dx  = 100*(pdi-mdi).abs()/(pdi+mdi).replace(0,np.nan)
    return rma(dx, adx_p)

# ── Backtest de um ativo ────────────────────────────────────────────────────────
def rodar(symbol, df, df_btc, btcd):
    try:
        close = df['close']
        anos  = (df.index[-1]-df.index[0]).days/365.25
        if anos < 1: return None

        st_btc   = supertrend(df_btc, BTC_ATR_MULT, BTC_ATR_P).reindex(df.index, method='ffill')
        adx_v    = adx(df, DI_LEN, ADX_LEN)
        adx_ok   = adx_v > ADX_THRESH
        es_      = ema(close, EMA_SHORT)
        el_      = ema(close, EMA_LONG)
        cx_up    = (es_.shift(1)<=el_.shift(1))&(es_>el_)
        cx_dn    = (es_.shift(1)>=el_.shift(1))&(es_<el_)

        btcd_a   = btcd.reindex(df.index, method='ffill')
        be_s     = ema(btcd_a, BTCD_EMA_S)
        be_l     = ema(btcd_a, BTCD_EMA_L)
        var30    = btcd_a.pct_change(30)*100
        dom_l    = (be_s<be_l)&(var30<0.1)
        dom_s    = (be_s>be_l)&(var30>-0.1)

        btc_cl   = df_btc['close'].reindex(df.index, method='ffill')
        var_btc  = btc_cl.pct_change(30)*100
        fr_val   = var_btc-(var30*FR_PESO)
        fr_pos   = fr_val> FR_THRESH if USE_FR else pd.Series(True,index=df.index)
        fr_neg   = fr_val<-FR_THRESH if USE_FR else pd.Series(True,index=df.index)

        # Tier classifier (volatilidade + correlação com BTC)
        atr_a     = atr(df, 14)
        vol_a     = (atr_a / close) * 100
        corr_btc  = close.rolling(20).corr(btc_cl)
        vol_score = pd.Series(np.where(vol_a<=1.5,95,np.where(vol_a<=3.0,75,np.where(vol_a<=4.5,60,np.where(vol_a<=6.75,40,20)))),index=df.index)
        corr_score= pd.Series(np.where(corr_btc>=0.8,100,np.where(corr_btc>=0.6,70,40)),index=df.index)
        tier_ok   = ((vol_score*0.7)+(corr_score*0.3)) >= 50

        bull = (st_btc==-1)&dom_l&fr_pos
        bear = (st_btc== 1)&dom_s&fr_neg

        rsi_v  = rsi(close, RSI_PERIOD)
        ex_l_r = (rsi_v.shift(1)>=RSI_OB)&(rsi_v<RSI_OB)
        ex_s_r = (rsi_v.shift(1)<=RSI_OS)&(rsi_v>RSI_OS)
        ex_l   = ex_l_r|(~bull) if MISALIGN else ex_l_r
        ex_s   = ex_s_r|(~bear) if MISALIGN else ex_s_r

        entries = adx_ok&cx_up&bull&tier_ok
        shorts  = adx_ok&cx_dn&bear&tier_ok

        pf = vbt.Portfolio.from_signals(
            close=close,
            entries=entries, exits=ex_l,
            short_entries=shorts, short_exits=ex_s,
            init_cash=CAPITAL, fees=TAXA, freq='30T'
        )
        stats = pf.stats()
        n = int(stats.get('Total Trades',0))
        if n < 50: return None

        wr  = float(stats.get('Win Rate [%]',0))
        ret = float(stats.get('Total Return [%]',0))
        sh  = float(stats.get('Sharpe Ratio',0))
        dd  = float(stats.get('Max Drawdown [%]',0))
        tr  = pf.trades.records_readable
        g   = tr[tr['PnL']>0]['PnL'].sum()
        l   = abs(tr[tr['PnL']<0]['PnL'].sum())
        pf_v = round(g/l,3) if l>0 else 999
        capital_final = CAPITAL*(1+ret/100)

        return {
            'symbol':symbol, 'trades':n,
            'tpd':round(n/(anos*365),2),
            'wr':round(wr,1), 'pf':pf_v,
            'retorno':round(ret,2), 'dd':round(dd,2),
            'sharpe':round(sh,3),
            'capital_final':round(capital_final,2),
            'anos':round(anos,1),
            'aprovado': wr>=50 and pf_v>=1.1 and sh>=1.0 and dd<=80
        }
    except Exception as e:
        print(f"  ERRO {symbol}: {e}")
        return None

# ── MAIN ───────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    print("="*100)
    print("BACKTEST EXPANSÃO — CRUZAMENTO MÁGICO — TODOS OS ATIVOS")
    print("="*100)
    print(f"Config: EMA {EMA_SHORT}/{EMA_LONG} | ADX {ADX_THRESH} | RSI {RSI_OB}/{RSI_OS} | ST {BTC_ATR_P}x{BTC_ATR_MULT}")
    print(f"BTCD EMA {BTCD_EMA_S}/{BTCD_EMA_L} | FR peso={FR_PESO} thr={FR_THRESH} | Capital ${CAPITAL:,}")
    print()

    df_btc = pd.read_parquet(f'{DATA_DIR}/BTC_USDT_30m.parquet')[START:END].copy()
    btcd   = pd.read_parquet('/root/lab_tecnico/data/BTCD_real_30m.parquet')['close'][START:END]

    resultados  = []
    aprovados   = []
    reprovados  = []
    sem_dados   = []

    print(f"{'Ativo':<14} {'T':>6} {'T/dia':>6} {'WR':>7} {'PF':>7} {'Ret%':>9} {'DD%':>7} {'Sharpe':>7} {'Capital Final':>14} {'Status':>10}")
    print("-"*100)

    for symbol, fname in TODOS_ATIVOS:
        path = f'{DATA_DIR}/{fname}'
        if not os.path.exists(path):
            print(f"  {'SEM DADOS':<14} {symbol}")
            sem_dados.append(symbol)
            continue

        df = pd.read_parquet(path)[START:END].copy()
        r  = rodar(symbol, df, df_btc, btcd)

        if r is None:
            print(f"  {'INSUFICIENTE':<96} {symbol}")
            reprovados.append({'symbol':symbol,'motivo':'<50 trades ou <1 ano'})
            continue

        status = "✅ APROVADO" if r['aprovado'] else "❌ REPROVADO"
        print(f"  {r['symbol']:<12} {r['trades']:>6} {r['tpd']:>6.2f} {r['wr']:>6.1f}% "
              f"{r['pf']:>7.3f} {r['retorno']:>9.2f}% {r['dd']:>6.2f}% {r['sharpe']:>7.3f} "
              f"${r['capital_final']:>13,.2f}  {status}")

        resultados.append(r)
        if r['aprovado']:
            aprovados.append(r)
        else:
            reprovados.append({**r,'motivo':'WR/PF/Sharpe/DD'})

    print("="*100)

    # ── Resumo ────────────────────────────────────────────────────────────────
    print(f"\nTESTADOS    : {len(resultados)+len(sem_dados)}")
    print(f"APROVADOS   : {len(aprovados)}")
    print(f"REPROVADOS  : {len(reprovados)}")
    print(f"SEM DADOS   : {len(sem_dados)}")

    if aprovados:
        print(f"\n{'─'*60}")
        print("LISTA FINAL — ATIVOS APROVADOS PARA OPERAR:")
        print(f"{'─'*60}")
        ap_sorted = sorted(aprovados, key=lambda x: x['sharpe'], reverse=True)
        for i, r in enumerate(ap_sorted, 1):
            print(f"  {i:>2}. {r['symbol']:<14} WR:{r['wr']}% | PF:{r['pf']} | Sharpe:{r['sharpe']} | Ret:{r['retorno']}% | DD:{r['dd']}%")

        df_ap = pd.DataFrame(ap_sorted)
        out = f'{OUT_DIR}/ativos_aprovados_expansao.csv'
        df_ap.to_csv(out, index=False)
        print(f"\nCSV salvo: {out}")

    df_all = pd.DataFrame(resultados)
    if not df_all.empty:
        df_all.to_csv(f'{OUT_DIR}/backtest_expansao_completo.csv', index=False)

    print("\nCONCLUÍDO.")
