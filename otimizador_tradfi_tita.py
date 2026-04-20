import os
import sys
import pandas as pd
import vectorbt as vbt
import numpy as np
import warnings
import gc
from tqdm import tqdm

sys.path.insert(0, '/root')
from core.physics import pipeline_fisica
warnings.filterwarnings("ignore")

def varredura_tita_tradfi():
    # =========================================================================
    # 1. ESCOLHA O ATIVO AQUI (Vamos começar pelo Ouro)
    # Opções: 'GOLD', 'SP500', 'EUR', 'JPY', 'OIL'
    # =========================================================================
    ASSET = 'GOLD'
    
    f30 = f'/root/data/ohlcv/{ASSET}_USDT_30m.parquet'
    f5 = f'/root/data/ohlcv/{ASSET}_USDT_5m.parquet'

    if not os.path.exists(f5) or not os.path.exists(f30):
        print(f"❌ Arquivos do {ASSET} não encontrados. Rode o minerador primeiro.")
        return

    df_30m = pipeline_fisica(pd.read_parquet(f30))
    df_5m = pipeline_fisica(pd.read_parquet(f5))

    df_30m_sync = df_30m.reindex(df_5m.index, method='ffill')
    df_5m['acceleration'] = df_5m['velocity'].diff()

    std_30m = df_30m_sync['close'].rolling(20).std()
    mean_30m = df_30m_sync['close'].rolling(20).mean()

    # =========================================================================
    # A MALHA FINA TRADFI (Ativos menos voláteis precisam de réguas menores)
    # =========================================================================
    SIGMAS = np.round(np.arange(0.1, 1.6, 0.1), 1)  # De 0.1 até 1.5
    SENSITIVITIES = [0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5]

    resultados = []

    combos = [(sig, sen) for sig in SIGMAS for sen in SENSITIVITIES]

    print(f"⚡ GÊNESIS: OTIMIZANDO TITÃ V6 PARA {ASSET} (60 DIAS DE DADOS)")
    print("-" * 75)

    with tqdm(total=len(combos), desc=f"Varrendo {ASSET}", leave=False) as pbar:
        for sig, sen in combos:
            
            # Lógica pura da Titã
            t_l_ent = (df_5m.close > mean_30m + (std_30m * sig)) & (df_30m_sync.velocity > sen) & (df_5m.acceleration > 0)
            t_s_ent = (df_5m.close < mean_30m - (std_30m * sig)) & (df_30m_sync.velocity < -sen) & (df_5m.acceleration < 0)

            t_l_ext = df_5m.close < mean_30m
            t_s_ext = df_5m.close > mean_30m

            # Limpeza de Conflitos (Proteção do VectorBT)
            t_l_ent = t_l_ent & ~t_l_ext
            t_s_ent = t_s_ent & ~t_s_ext

            if not t_l_ent.any() and not t_s_ent.any():
                pbar.update(1)
                continue

            # Usando taxa conservadora de 0.03% (Spread TradFi Bybit)
            pf = vbt.Portfolio.from_signals(
                df_5m.close, 
                entries=t_l_ent, exits=t_l_ext, 
                short_entries=t_s_ent, short_exits=t_s_ext, 
                fees=0.0003, freq="5m"
            )

            stats = pf.stats()
            pf_val = stats['Profit Factor']
            trades = stats['Total Trades']
            win_rate = stats['Win Rate [%]']

            # Filtro: Pelo menos 15 trades em 60 dias, e Profit Factor saudável
            if not pd.isna(pf_val) and not np.isinf(pf_val) and pf_val > 1.0 and trades >= 15:
                resultados.append({
                    'sig': sig, 'sen': sen, 'pf': pf_val, 
                    'trades': trades, 'wr': win_rate
                })
            
            pbar.update(1)

    # Classificação e Exibição
    if resultados:
        print(f"{'SIGMA (Muro)':<14} | {'SENS (Veloc)':<14} | {'PF':<6} | {'TRADES':<8} | {'WIN RATE'}")
        print("-" * 75)
        ranking = sorted(resultados, key=lambda x: x['pf'], reverse=True)[:15]
        for r in ranking:
            print(f"{r['sig']:<14.1f} | {r['sen']:<14.2f} | {r['pf']:<6.3f} | {int(r['trades']):<8} | {r['wr']:.2f}%")
    else:
        print(f"⚠️ A Titã não encontrou ressonância lucrativa com o ativo {ASSET} neste período de 60 dias.")

    del df_5m, df_30m, df_30m_sync
    gc.collect()

if __name__ == "__main__":
    varredura_tita_tradfi()
