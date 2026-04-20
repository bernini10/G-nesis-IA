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

def varredura_pendulo():
    f30 = '/root/data/ohlcv/BTC_USDT_30m.parquet'
    f5 = '/root/data/ohlcv/BTC_USDT_5m.parquet'

    if not os.path.exists(f5) or not os.path.exists(f30):
        print("❌ Arquivos do BTC não encontrados.")
        return

    df_30m = pipeline_fisica(pd.read_parquet(f30))
    df_5m = pipeline_fisica(pd.read_parquet(f5))

    df_30m_sync = df_30m.reindex(df_5m.index, method='ffill')
    df_5m['acceleration'] = df_5m['velocity'].diff()

    std_30m = df_30m_sync['close'].rolling(20).std()
    mean_30m = df_30m_sync['close'].rolling(20).mean()

    # AS PAREDES DE CONCRETO DA TITÃ (O Limite da Gaiola)
    sigma_tita = 0.5
    sens_tita = 0.5

    # A GAIOLA (A velocidade âncora TEM que estar morta)
    quarentena_ok = (df_30m_sync.velocity.abs() <= sens_tita)

    # MATRIZ DE BUSCA DO MICRO-CAIXOTE
    # A que distância do meio devemos comprar? (de 0.20 até 0.45 sigmas)
    INNER_SIGMAS_ENT = np.round(np.arange(0.20, 0.46, 0.05), 2)
    
    # Onde devemos fechar a operação? (Sair antes do meio, no meio, ou depois?)
    INNER_SIGMAS_EXT = np.round(np.arange(0.00, 0.16, 0.05), 2)
    
    # Força da Mola (Qual a aceleração mínima exigida para confirmar o repique?)
    ACCEL_TRIGGERS = [0.0, 0.1, 0.2]

    best_pf = 0
    resultados = []

    combos = [(ent, ext, acc) for ent in INNER_SIGMAS_ENT for ext in INNER_SIGMAS_EXT for acc in ACCEL_TRIGGERS]

    print("⚡ GÊNESIS: VARRENDO A MICROFÍSICA DO CAIXOTE (BTC)")
    print("-" * 75)

    with tqdm(total=len(combos), desc="Mapeando Pêndulo", leave=False) as pbar:
        for inner_ent, inner_ext, acc_trigger in combos:
            
            # LÓGICA DETERMINÍSTICA (Ricochete sem quebrar o muro da Titã)
            # 1. Está na quarentena
            # 2. Preço ultrapassou a linha interna de entrada
            # 3. Preço NÃO quebrou a linha externa da Titã (Falso Rompimento descartado)
            # 4. Aceleração virou a favor do trade com a força exigida
            
            p_l_ent = quarentena_ok & \
                      (df_5m.close <= mean_30m - (std_30m * inner_ent)) & \
                      (df_5m.close > mean_30m - (std_30m * sigma_tita)) & \
                      (df_5m.acceleration > acc_trigger)
                      
            p_s_ent = quarentena_ok & \
                      (df_5m.close >= mean_30m + (std_30m * inner_ent)) & \
                      (df_5m.close < mean_30m + (std_30m * sigma_tita)) & \
                      (df_5m.acceleration < -acc_trigger)

            # Saída cirúrgica: tocou na linha de fuga
            p_l_ext = (df_5m.close >= mean_30m - (std_30m * inner_ext))
            p_s_ext = (df_5m.close <= mean_30m + (std_30m * inner_ext))

            if not p_l_ent.any() and not p_s_ent.any():
                pbar.update(1)
                continue

            pf_pend = vbt.Portfolio.from_signals(
                df_5m.close, 
                entries=p_l_ent, exits=p_l_ext, 
                short_entries=p_s_ent, short_exits=p_s_ext, 
                fees=0.001, freq="5m"
            )

            stats = pf_pend.stats()
            pf_val = stats['Profit Factor']
            trades = stats['Total Trades']

            # Buscando Alta Frequência viável (Mínimo de 300 trades)
            if not pd.isna(pf_val) and not np.isinf(pf_val) and pf_val > 0.8 and trades >= 300:
                resultados.append({
                    'ent': inner_ent, 'ext': inner_ext, 'acc': acc_trigger, 
                    'pf': pf_val, 'trades': trades, 'ret': stats['Total Return [%]']
                })
            
            pbar.update(1)

    # Classificação e Exibição
    if resultados:
        print(f"{'INNER ENT (Σ)':<14} | {'INNER EXT (Σ)':<14} | {'ACCEL':<7} | {'PF':<6} | {'TRADES':<8} | {'RETORNO'}")
        print("-" * 75)
        ranking = sorted(resultados, key=lambda x: x['pf'], reverse=True)[:10]
        for r in ranking:
            print(f"{r['ent']:<14.2f} | {r['ext']:<14.2f} | {r['acc']:<7.1f} | {r['pf']:<6.3f} | {int(r['trades']):<8} | {r['ret']:.2f}%")
    else:
        print("⚠️ A microfísica interna não encontrou ressonância lucrativa com essas taxas.")

    del df_5m, df_30m, df_30m_sync
    gc.collect()

if __name__ == "__main__":
    varredura_pendulo()
