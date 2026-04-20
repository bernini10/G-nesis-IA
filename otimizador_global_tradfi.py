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

def varredura_total_tradfi():
    ativos = ['GOLD', 'SP500', 'EUR', 'JPY', 'OIL']
    
    # Malha Fina Extrema: 0.01 a 3.00
    SIGMAS = np.round(np.arange(0.01, 3.01, 0.01), 2)
    SENSITIVITIES = [0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5]

    melhores_resultados = {}

    print("⚡ GÊNESIS: OTIMIZAÇÃO GLOBAL TRADFI (MICRO-CIRURGIA)")
    print(f"Alvo: Encontrar o melhor setup único para cada um dos {len(ativos)} ativos.")
    print("-" * 75)

    for asset in ativos:
        f30 = f'/root/data/ohlcv/{asset}_USDT_30m.parquet'
        f5 = f'/root/data/ohlcv/{asset}_USDT_5m.parquet'

        if not os.path.exists(f5) or not os.path.exists(f30):
            print(f"⚠️ {asset}: Arquivos não encontrados. Pulando...")
            continue
            
        df_30m = pipeline_fisica(pd.read_parquet(f30))
        df_5m = pipeline_fisica(pd.read_parquet(f5))

        df_30m_sync = df_30m.reindex(df_5m.index, method='ffill')
        df_5m['acceleration'] = df_5m['velocity'].diff()

        # Isolando arrays do Pandas para o loop rodar mais rápido
        std_30m = df_30m_sync['close'].rolling(20).std()
        mean_30m = df_30m_sync['close'].rolling(20).mean()
        vel_30m = df_30m_sync['velocity']
        acc_5m = df_5m['acceleration']
        close_5m = df_5m['close']

        melhor_combo = None
        maior_pf = 0

        combos = [(sig, sen) for sig in SIGMAS for sen in SENSITIVITIES]
        
        with tqdm(total=len(combos), desc=f"Processando {asset}", leave=False) as pbar:
            for sig, sen in combos:
                # O motor da Titã V6
                t_l_ent = (close_5m > mean_30m + (std_30m * sig)) & (vel_30m > sen) & (acc_5m > 0)
                t_s_ent = (close_5m < mean_30m - (std_30m * sig)) & (vel_30m < -sen) & (acc_5m < 0)

                t_l_ext = close_5m < mean_30m
                t_s_ext = close_5m > mean_30m

                # Limpeza de vetor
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

                # Filtro de Seleção (Mínimo 15 trades para validar consistência)
                if not pd.isna(pf_val) and not np.isinf(pf_val) and pf_val > 1.0 and trades >= 15:
                    if pf_val > maior_pf:
                        maior_pf = pf_val
                        melhor_combo = {
                            'sig': sig, 'sen': sen, 'pf': pf_val, 
                            'trades': trades, 'wr': win_rate
                        }
                
                pbar.update(1)

        # Guarda apenas o vencedor deste ativo
        if melhor_combo:
            melhores_resultados[asset] = melhor_combo
        
        # Limpa a memória RAM para o próximo ativo não travar o servidor
        del df_5m, df_30m, df_30m_sync, std_30m, mean_30m, vel_30m, acc_5m, close_5m
        gc.collect()

    print("\n" + "="*75)
    print("🏆 RESULTADOS FINAIS: A FÍSICA PERFEITA DE CADA ATIVO (TRADFI)")
    print("="*75)
    print(f"{'ATIVO':<8} | {'SIGMA':<6} | {'SENS':<6} | {'PF':<6} | {'TRADES':<8} | {'WIN RATE'}")
    print("-" * 75)
    
    if melhores_resultados:
        for asset, res in melhores_resultados.items():
            print(f"{asset:<8} | {res['sig']:<6.2f} | {res['sen']:<6.2f} | {res['pf']:<6.3f} | {int(res['trades']):<8} | {res['wr']:.2f}%")
    else:
        print("⚠️ Nenhum ativo sobreviveu aos filtros da Titã.")
    print("="*75)

if __name__ == "__main__":
    varredura_total_tradfi()

