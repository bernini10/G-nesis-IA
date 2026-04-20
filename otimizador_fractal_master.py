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

def varredura_fractal_master():
    # A MATRIZ FRACTAL COMPLETA
    pares_tf = [
        ('1h', '15m'), ('1h', '5m'), ('1h', '1m'),   # Macro Caixotes
        ('30m', '5m'), ('30m', '1m'),                # Caixotes Titã
        ('15m', '5m'), ('15m', '1m'),                # Caixotes Médios
        ('5m', '1m')                                 # Micro Caixote (Hyper-Scalping)
    ]
    asset = 'BTC'
    
    # Matriz Interna (Sigmas de Entrada e Saída)
    INNER_SIGMAS_ENT = np.round(np.arange(0.20, 0.46, 0.05), 2)
    INNER_SIGMAS_EXT = np.round(np.arange(0.00, 0.16, 0.05), 2)

    resultados = []

    print("⚡ GÊNESIS: MATRIZ FRACTAL EXPANDIDA (1H até 1M)")
    print("-" * 75)

    for tf_ancora, tf_acao in pares_tf:
        f_anc = f'/root/data/ohlcv/{asset}_USDT_{tf_ancora}.parquet'
        f_act = f'/root/data/ohlcv/{asset}_USDT_{tf_acao}.parquet'

        if not os.path.exists(f_anc) or not os.path.exists(f_act):
            print(f"⚠️ Dados insuficientes para {tf_ancora}/{tf_acao}. Verifique os arquivos .parquet.")
            continue

        try:
            df_anc = pipeline_fisica(pd.read_parquet(f_anc))
            df_act = pipeline_fisica(pd.read_parquet(f_act))

            # Sincronização Fractal
            df_anc_sync = df_anc.reindex(df_act.index, method='ffill')
            df_act['acceleration'] = df_act['velocity'].diff()

            std_anc = df_anc_sync['close'].rolling(20).std()
            mean_anc = df_anc_sync['close'].rolling(20).mean()

            # Fronteiras da Titã (Base estrutural)
            sigma_tita = 0.5
            sens_tita = 0.5 

            # A âncora macro tem que estar inerte
            quarentena_ok = (df_anc_sync.velocity.abs() <= sens_tita)

            combos = [(ent, ext) for ent in INNER_SIGMAS_ENT for ext in INNER_SIGMAS_EXT]
            
            with tqdm(total=len(combos), desc=f"Cruzando {tf_ancora}/{tf_acao}", leave=False) as pbar:
                for inner_ent, inner_ext in combos:
                    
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

                    pf = vbt.Portfolio.from_signals(
                        df_act.close,
                        entries=p_l_ent, exits=p_l_ext,
                        short_entries=p_s_ent, short_exits=p_s_ext,
                        fees=0.001, freq=tf_acao
                    )
                    
                    stats = pf.stats()
                    pf_val = stats['Profit Factor']
                    trades = stats['Total Trades']
                    
                    # Filtro mantido: Frequência acima de 300 trades
                    if not pd.isna(pf_val) and not np.isinf(pf_val) and pf_val > 0.8 and trades >= 300:
                        resultados.append({
                            'tf_anc': tf_ancora, 'tf_act': tf_acao,
                            'ent': inner_ent, 'ext': inner_ext,
                            'pf': pf_val, 'trades': trades, 'ret': stats['Total Return [%]']
                        })
                    
                    pbar.update(1)
                    
            del df_anc, df_act, df_anc_sync, std_anc, mean_anc
            gc.collect()

        except Exception as e:
            print(f"❌ Erro no par {tf_ancora}/{tf_acao}: {e}")

    if resultados:
        print(f"\n{'ÂNCORA':<8} | {'AÇÃO':<6} | {'IN_ENT (Σ)':<11} | {'IN_EXT (Σ)':<11} | {'PF':<6} | {'TRADES':<8} | {'RETORNO'}")
        print("-" * 75)
        ranking = sorted(resultados, key=lambda x: x['pf'], reverse=True)[:15]
        for r in ranking:
            print(f"{r['tf_anc']:<8} | {r['tf_act']:<6} | {r['ent']:<11.2f} | {r['ext']:<11.2f} | {r['pf']:<6.3f} | {int(r['trades']):<8} | {r['ret']:.2f}%")
    else:
        print("\n⚠️ Nenhuma combinação na Matriz Fractal Expandida venceu as taxas de corretagem no BTC.")

if __name__ == "__main__":
    varredura_fractal_master()

