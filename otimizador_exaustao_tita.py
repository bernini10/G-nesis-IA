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

def varredura_exaustao():
    asset = 'BTC'
    f30 = f'/root/data/ohlcv/{asset}_USDT_30m.parquet'
    f5 = f'/root/data/ohlcv/{asset}_USDT_5m.parquet'

    if not os.path.exists(f5) or not os.path.exists(f30):
        print(f"❌ Arquivos do {asset} não encontrados.")
        return

    df_30m = pipeline_fisica(pd.read_parquet(f30))
    df_5m = pipeline_fisica(pd.read_parquet(f5))

    df_30m_sync = df_30m.reindex(df_5m.index, method='ffill')
    df_5m['acceleration'] = df_5m['velocity'].diff()

    std_30m = df_30m_sync['close'].rolling(20).std()
    mean_30m = df_30m_sync['close'].rolling(20).mean()
    vel_30m = df_30m_sync['velocity']
    acc_5m = df_5m['acceleration']
    close_5m = df_5m['close']

    # Vamos testar os Sigmas clássicos da Titã no BTC
    SIGMAS = np.round(np.arange(0.3, 0.9, 0.1), 1)
    SENSITIVITIES = [0.1, 0.3, 0.5, 0.7]

    resultados = []
    combos = [(sig, sen) for sig in SIGMAS for sen in SENSITIVITIES]

    print("⚡ GÊNESIS: TESTE DE SAÍDA POR EXAUSTÃO DE MOMENTO (BTC 30m/5m)")
    print("-" * 80)

    with tqdm(total=len(combos), desc="Varrendo Exaustão", leave=False) as pbar:
        for sig, sen in combos:
            
            # GATILHO DE ENTRADA (Original Titã)
            t_l_ent = (close_5m > mean_30m + (std_30m * sig)) & (vel_30m > sen) & (acc_5m > 0)
            t_s_ent = (close_5m < mean_30m - (std_30m * sig)) & (vel_30m < -sen) & (acc_5m < 0)

            # =========================================================================
            # A NOVA LÓGICA DE SAÍDA (A sua ideia)
            # =========================================================================
            # 1. Saída de Lucro: Aceleração inverteu e ainda estamos acima do muro
            saida_lucro_l = (acc_5m < 0) & (close_5m > mean_30m + (std_30m * sig))
            saida_lucro_s = (acc_5m > 0) & (close_5m < mean_30m - (std_30m * sig))

            # 2. Saída de Emergência: Voltou para a Média de 20
            saida_emergencia_l = close_5m < mean_30m
            saida_emergencia_s = close_5m > mean_30m

            # FUSÃO DAS SAÍDAS
            t_l_ext = saida_lucro_l | saida_emergencia_l
            t_s_ext = saida_lucro_s | saida_emergencia_s

            # Limpeza do vetor
            t_l_ent = t_l_ent & ~t_l_ext
            t_s_ent = t_s_ent & ~t_s_ext

            if not t_l_ent.any() and not t_s_ent.any():
                pbar.update(1)
                continue

            pf = vbt.Portfolio.from_signals(
                close_5m, 
                entries=t_l_ent, exits=t_l_ext, 
                short_entries=t_s_ent, short_exits=t_s_ext, 
                fees=0.001, freq="5m"
            )

            stats = pf.stats()
            pf_val = stats['Profit Factor']
            trades = stats['Total Trades']
            win_rate = stats['Win Rate [%]']

            # Pegando a Titã original para comparar no mesmo Sigma
            t_l_ext_orig = close_5m < mean_30m
            t_s_ext_orig = close_5m > mean_30m
            pf_orig = vbt.Portfolio.from_signals(
                close_5m, entries=t_l_ent, exits=t_l_ext_orig, short_entries=t_s_ent, short_exits=t_s_ext_orig, fees=0.001, freq="5m"
            )
            pf_orig_val = pf_orig.stats()['Profit Factor']

            if not pd.isna(pf_val) and not np.isinf(pf_val) and trades > 50:
                resultados.append({
                    'sig': sig, 'sen': sen, 'pf_novo': pf_val, 
                    'pf_orig': pf_orig_val, 'trades': trades, 'wr': win_rate
                })
            
            pbar.update(1)

    if resultados:
        print(f"{'SIGMA':<6} | {'SENS':<6} | {'PF NOVO':<8} | {'PF ORIG.':<8} | {'TRADES':<8} | {'WIN RATE'}")
        print("-" * 80)
        ranking = sorted(resultados, key=lambda x: x['pf_novo'], reverse=True)[:15]
        for r in ranking:
            # Destaca se a sua ideia venceu a original
            status = "🚀 VENCEU" if r['pf_novo'] > r['pf_orig'] else "⚠️ PERDEU"
            print(f"{r['sig']:<6.1f} | {r['sen']:<6.1f} | {r['pf_novo']:<8.3f} | {r['pf_orig']:<8.3f} | {int(r['trades']):<8} | {r['wr']:.2f}% | {status}")
    else:
        print("Nenhum resultado processado com relevância.")

if __name__ == "__main__":
    varredura_exaustao()

