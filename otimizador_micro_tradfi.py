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

def varredura_micro_tradfi():
    ativos = ['GOLD', 'SP500', 'EUR', 'JPY', 'OIL']
    
    # O MICRO-MUNDO: Descendo aos milésimos
    SIGMAS = [0.001, 0.005, 0.01, 0.03, 0.05, 0.08, 0.1, 0.2]
    # Sensibilidade de escala Forex (0.0001 é 1 pip)
    SENSITIVITIES = [0.0001, 0.0005, 0.001, 0.005, 0.01, 0.02]

    melhores_resultados = {}

    print("⚡ GÊNESIS: OTIMIZAÇÃO ULTRA-MICRO (RESGATE FOREX E COMMODITIES)")
    print("-" * 80)

    for asset in ativos:
        f30 = f'/root/data/ohlcv/{asset}_USDT_30m.parquet'
        f5 = f'/root/data/ohlcv/{asset}_USDT_5m.parquet'

        if not os.path.exists(f5) or not os.path.exists(f30):
            print(f"⚠️ {asset}: Arquivos não encontrados.")
            continue
            
        df_30m = pipeline_fisica(pd.read_parquet(f30))
        df_5m = pipeline_fisica(pd.read_parquet(f5))

        df_30m_sync = df_30m.reindex(df_5m.index, method='ffill')
        df_5m['acceleration'] = df_5m['velocity'].diff()

        std_30m = df_30m_sync['close'].rolling(20).std()
        mean_30m = df_30m_sync['close'].rolling(20).mean()
        vel_30m = df_30m_sync['velocity']
        acc_5m = df_5m['acceleration']
        close_5m = df_5m['close']

        melhor_combo = None
        maior_pf = 0
        max_trades_vistos = 0 # Para sabermos se o bot pelo menos tentou operar

        combos = [(sig, sen) for sig in SIGMAS for sen in SENSITIVITIES]
        
        with tqdm(total=len(combos), desc=f"Mapeando {asset}", leave=False) as pbar:
            for sig, sen in combos:
                t_l_ent = (close_5m > mean_30m + (std_30m * sig)) & (vel_30m > sen) & (acc_5m > 0)
                t_s_ent = (close_5m < mean_30m - (std_30m * sig)) & (vel_30m < -sen) & (acc_5m < 0)

                t_l_ext = close_5m < mean_30m
                t_s_ext = close_5m > mean_30m

                t_l_ent = t_l_ent & ~t_l_ext
                t_s_ent = t_s_ent & ~t_s_ext

                if not t_l_ent.any() and not t_s_ent.any():
                    pbar.update(1)
                    continue

                pf = vbt.Portfolio.from_signals(
                    close_5m, 
                    entries=t_l_ent, exits=t_l_ext, 
                    short_entries=t_s_ent, short_exits=t_s_ext, 
                    fees=0.0003, freq="5m"
                )

                stats = pf.stats()
                pf_val = stats['Profit Factor']
                trades = stats['Total Trades']
                win_rate = stats['Win Rate [%]']

                if not pd.isna(trades) and trades > max_trades_vistos:
                    max_trades_vistos = trades

                if not pd.isna(pf_val) and not np.isinf(pf_val) and pf_val > 1.0 and trades >= 15:
                    if pf_val > maior_pf:
                        maior_pf = pf_val
                        melhor_combo = {
                            'sig': sig, 'sen': sen, 'pf': pf_val, 
                            'trades': trades, 'wr': win_rate
                        }
                
                pbar.update(1)

        if melhor_combo:
            melhores_resultados[asset] = melhor_combo
        else:
            # Mostra o porquê o ativo falhou
            print(f"⚠️ {asset}: Falhou. Max Trades alcançados em uma config: {int(max_trades_vistos)}. O spread da corretora comeu o lucro ou não teve tendência.")
        
        del df_5m, df_30m, df_30m_sync, std_30m, mean_30m, vel_30m, acc_5m, close_5m
        gc.collect()

    print("\n" + "="*80)
    print("🏆 RESULTADOS FINAIS: O MICRO-MUNDO TRADFI")
    print("="*80)
    print(f"{'ATIVO':<8} | {'SIGMA':<8} | {'SENS':<8} | {'PF':<6} | {'TRADES':<8} | {'WIN RATE'}")
    print("-" * 80)
    
    if melhores_resultados:
        for asset, res in melhores_resultados.items():
            print(f"{asset:<8} | {res['sig']:<8.3f} | {res['sen']:<8.4f} | {res['pf']:<6.3f} | {int(res['trades']):<8} | {res['wr']:.2f}%")
    print("="*80)

if __name__ == "__main__":
    varredura_micro_tradfi()

