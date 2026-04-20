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

def varredura_macro_tradfi():
    ativos = ['GOLD', 'SP500', 'OIL']
    
    # O MACRO-MUNDO: Testando desde milésimos até barreiras diárias gigantes
    SIGMAS = [0.001, 0.01, 0.05, 0.1, 0.2, 0.5, 0.8, 1.0, 1.5, 2.0]
    SENSITIVITIES = [0.001, 0.005, 0.01, 0.02, 0.05, 0.1]

    melhores_resultados = {}

    print("⚡ GÊNESIS: OTIMIZAÇÃO MACRO TRADFI (2 ANOS DE DADOS - 1D / 1H)")
    print("-" * 80)

    for asset in ativos:
        f1d = f'/root/data/ohlcv/{asset}_USDT_1d.parquet'
        f1h = f'/root/data/ohlcv/{asset}_USDT_1h.parquet'

        if not os.path.exists(f1h) or not os.path.exists(f1d):
            print(f"⚠️ {asset}: Arquivos não encontrados.")
            continue
            
        df_1d = pipeline_fisica(pd.read_parquet(f1d))
        df_1h = pipeline_fisica(pd.read_parquet(f1h))

        # Sincroniza o Diário (Âncora) com o 1 Hora (Ação)
        df_1d_sync = df_1d.reindex(df_1h.index, method='ffill')
        df_1h['acceleration'] = df_1h['velocity'].diff()

        # O Muro agora é a Média e o Desvio Padrão do Gráfico DIÁRIO
        std_1d = df_1d_sync['close'].rolling(20).std()
        mean_1d = df_1d_sync['close'].rolling(20).mean()
        vel_1d = df_1d_sync['velocity']
        acc_1h = df_1h['acceleration']
        close_1h = df_1h['close']

        melhor_combo = None
        maior_pf = 0

        combos = [(sig, sen) for sig in SIGMAS for sen in SENSITIVITIES]
        
        with tqdm(total=len(combos), desc=f"Testando 2 Anos de {asset}", leave=False) as pbar:
            for sig, sen in combos:
                # Gatilho de Entrada da Titã
                t_l_ent = (close_1h > mean_1d + (std_1d * sig)) & (vel_1d > sen) & (acc_1h > 0)
                t_s_ent = (close_1h < mean_1d - (std_1d * sig)) & (vel_1d < -sen) & (acc_1h < 0)

                # Gatilho de Saída
                t_l_ext = close_1h < mean_1d
                t_s_ext = close_1h > mean_1d

                # Limpeza
                t_l_ent = t_l_ent & ~t_l_ext
                t_s_ent = t_s_ent & ~t_s_ext

                if not t_l_ent.any() and not t_s_ent.any():
                    pbar.update(1)
                    continue

                pf = vbt.Portfolio.from_signals(
                    close_1h, 
                    entries=t_l_ent, exits=t_l_ext, 
                    short_entries=t_s_ent, short_exits=t_s_ext, 
                    fees=0.0003, freq="1h"
                )

                stats = pf.stats()
                pf_val = stats['Profit Factor']
                trades = stats['Total Trades']
                win_rate = stats['Win Rate [%]']

                # Filtro: Precisa sobreviver com PF > 1.2 e ter ao menos 20 operações nesses 2 anos
                if not pd.isna(pf_val) and not np.isinf(pf_val) and pf_val > 1.2 and trades >= 20:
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
            print(f"⚠️ {asset}: Nenhuma configuração sobreviveu consistentemente aos 2 anos com PF > 1.2.")
        
        del df_1h, df_1d, df_1d_sync, std_1d, mean_1d, vel_1d, acc_1h, close_1h
        gc.collect()

    print("\n" + "="*80)
    print("🏆 RESULTADOS 2 ANOS (1D / 1H): O TESTE DE RESISTÊNCIA TRADFI")
    print("="*80)
    print(f"{'ATIVO':<8} | {'SIGMA':<8} | {'SENS':<8} | {'PF':<6} | {'TRADES':<8} | {'WIN RATE'}")
    print("-" * 80)
    
    if melhores_resultados:
        for asset, res in melhores_resultados.items():
            print(f"{asset:<8} | {res['sig']:<8.3f} | {res['sen']:<8.3f} | {res['pf']:<6.3f} | {int(res['trades']):<8} | {res['wr']:.2f}%")
    print("="*80)

if __name__ == "__main__":
    varredura_macro_tradfi()

