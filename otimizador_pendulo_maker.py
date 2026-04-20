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

def varredura_pendulo_maker():
    # Adicionando o TF de 4h para ter caixotes mais largos
    pares_tf = [
        ('4h', '5m'), ('4h', '1m'),
        ('1h', '5m'), ('1h', '1m'),
        ('30m', '1m')
    ]
    asset = 'BTC'
    
    INNER_SIGMAS_ENT = np.round(np.arange(0.20, 0.46, 0.05), 2)
    INNER_SIGMAS_EXT = np.round(np.arange(0.00, 0.16, 0.05), 2)

    resultados = []

    print("⚡ GÊNESIS: TESTE HFT COM TAXAS MAKER (0.02%) E MACRO-CAIXOTES")
    print("-" * 75)

    for tf_ancora, tf_acao in pares_tf:
        f_anc = f'/root/data/ohlcv/{asset}_USDT_{tf_ancora}.parquet'
        f_act = f'/root/data/ohlcv/{asset}_USDT_{tf_acao}.parquet'

        if not os.path.exists(f_anc) or not os.path.exists(f_act):
            continue

        try:
            df_anc = pipeline_fisica(pd.read_parquet(f_anc))
            df_act = pipeline_fisica(pd.read_parquet(f_act))

            # Anti-Lookahead Bias (Vela fechada)
            df_anc_shifted = df_anc.shift(1)
            df_anc_sync = df_anc_shifted.reindex(df_act.index, method='ffill')
            
            df_act['acceleration'] = df_act['velocity'].diff()

            std_anc = df_anc_sync['close'].rolling(20).std()
            mean_anc = df_anc_sync['close'].rolling(20).mean()

            sigma_tita = 0.5
            sens_tita = 0.5 

            quarentena_ok = (df_anc_sync.velocity.abs() <= sens_tita)

            combos = [(ent, ext) for ent in INNER_SIGMAS_ENT for ext in INNER_SIGMAS_EXT]
            
            with tqdm(total=len(combos), desc=f"Cruzando {tf_ancora}/{tf_acao}", leave=False) as pbar:
                for inner_ent, inner_ext in combos:
                    
                    # LONG E SHORT SIMULTÂNEOS ATUANDO NAS DUAS BORDAS
                    p_l_ent = quarentena_ok & \
                              (df_act.close <= mean_anc - (std_anc * inner_ent)) & \
                              (df_act.close > mean_anc - (std_anc * sigma_tita)) & \
                              (df_act.acceleration > 0)
                              
                    p_s_ent = quarentena_ok & \
                              (df_act.close >= mean_anc + (std_anc * inner_ent)) & \
                              (df_act.close < mean_anc + (std_anc * sigma_tita)) & \
                              (df_act.acceleration < 0)

                    p_l_ext = (df_act.close >= mean_anc - (std_anc * inner_ext))
                    p_s_ext = (df_act.close <= mean_anc + (std_anc * inner_ext))

                    if not p_l_ent.any() and not p_s_ent.any():
                        pbar.update(1)
                        continue

                    # ==========================================================
                    # A MUDANÇA: Taxas Maker de 0.02% (Limites) em vez de 0.1%
                    # ==========================================================
                    pf = vbt.Portfolio.from_signals(
                        df_act.close,
                        entries=p_l_ent, exits=p_l_ext,
                        short_entries=p_s_ent, short_exits=p_s_ext,
                        fees=0.0002, freq=tf_acao
                    )
                    
                    stats = pf.stats()
                    pf_val = stats['Profit Factor']
                    trades = stats['Total Trades']
                    
                    if not pd.isna(pf_val) and not np.isinf(pf_val) and pf_val > 0.8 and trades >= 300:
                        resultados.append({
                            'tf_anc': tf_ancora, 'tf_act': tf_acao,
                            'ent': inner_ent, 'ext': inner_ext,
                            'pf': pf_val, 'trades': trades
                        })
                    
                    pbar.update(1)
                    
            del df_anc, df_act, df_anc_sync, std_anc, mean_anc, df_anc_shifted
            gc.collect()

        except Exception as e:
            print(f"❌ Erro no par {tf_ancora}/{tf_acao}: {e}")

    if resultados:
        print(f"\n{'ÂNCORA':<8} | {'AÇÃO':<6} | {'IN_ENT (Σ)':<11} | {'IN_EXT (Σ)':<11} | {'PF':<6} | {'TRADES':<8}")
        print("-" * 65)
        ranking = sorted(resultados, key=lambda x: x['pf'], reverse=True)[:15]
        for r in ranking:
            print(f"{r['tf_anc']:<8} | {r['tf_act']:<6} | {r['ent']:<11.2f} | {r['ext']:<11.2f} | {r['pf']:<6.3f} | {int(r['trades']):<8}")
    else:
        print("\n⚠️ O Atrito venceu. O mercado é estreito demais para cobrir até mesmo taxas Maker nesta faixa de Sigma.")

if __name__ == "__main__":
    varredura_pendulo_maker()

