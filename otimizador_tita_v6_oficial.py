import os
import sys
import pandas as pd
import vectorbt as vbt
import numpy as np
import warnings
import gc
from tqdm import tqdm

# Caminho blindado para a raiz do seu bot
sys.path.insert(0, '/root')
from core.physics import pipeline_fisica

warnings.filterwarnings("ignore")

SIGMAS = [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 1.0]
VEL_ANCORAS = [0.3, 0.5, 0.7, 1.0]
ASSETS = ['ETH', 'SOL', 'BNB', 'ADA', 'XRP', 'LTC', 'LINK', 'BCH', 'DOT', 'DOGE']
DATA_DIR = '/root/data/ohlcv'

print(f"⚡ INICIANDO OTIMIZAÇÃO GÊNESIS PRO V6 (TITÃ)")
print(f"{'ATIVO':<8} | {'SIGMA':<6} | {'V_ANC':<6} | {'PF':<8} | {'TRADES':<8}")
print("-" * 60)

resultados_finais = []

for asset in ASSETS:
    try:
        f5m = f"{DATA_DIR}/{asset}_USDT_5m.parquet"
        f30m = f"{DATA_DIR}/{asset}_USDT_30m.parquet"

        if not os.path.exists(f5m) or not os.path.exists(f30m):
            continue

        # =========================================================
        # PONTO ZERO APLICADO: Carregamento exato do seu script 
        # (Sem cortes de colunas, sem conversão para float32)
        # =========================================================
        df_5m = pipeline_fisica(pd.read_parquet(f5m))
        df_30m = pipeline_fisica(pd.read_parquet(f30m))

        df_30m_sync = df_30m.reindex(df_5m.index, method='ffill')
        df_5m['acceleration'] = df_5m['velocity'].diff()

        std_30m = df_30m_sync['close'].rolling(20).std()
        mean_30m = df_30m_sync['close'].rolling(20).mean()

        best_pf = 0
        best_params = {}

        combos = [(s, v) for s in SIGMAS for v in VEL_ANCORAS]
        
        with tqdm(total=len(combos), desc=f"Testando {asset}", leave=False) as pbar:
            for sigma, v_anc in combos:
                # LÓGICA ORIGINAL EXATA DA TITÃ V6
                l_ent = (df_5m.close > mean_30m + (std_30m * sigma)) & \
                        (df_30m_sync.velocity > v_anc) & \
                        (df_5m.acceleration > 0)
                l_ext = df_5m.close < mean_30m

                s_ent = (df_5m.close < mean_30m - (std_30m * sigma)) & \
                        (df_30m_sync.velocity < -v_anc) & \
                        (df_5m.acceleration < 0)
                s_ext = df_5m.close > mean_30m

                pf_bt = vbt.Portfolio.from_signals(
                    df_5m.close,
                    entries=l_ent, exits=l_ext,
                    short_entries=s_ent, short_exits=s_ext,
                    fees=0.001, freq="5m"
                )

                stats = pf_bt.stats()
                res_pf = stats['Profit Factor']
                trades = stats['Total Trades']

                # Verifica se o PF é válido numérico e tem trades suficientes
                if not pd.isna(res_pf) and not np.isinf(res_pf) and res_pf > best_pf and trades >= 100:
                    best_pf = res_pf
                    best_params = {'sigma': sigma, 'v_anc': v_anc, 'trades': trades}
                
                pbar.update(1)

        if best_pf > 0:
            print(f"{asset:<8} | {best_params['sigma']:<6.1f} | {best_params['v_anc']:<6.1f} | {best_pf:<8.3f} | {int(best_params['trades'])}")
            resultados_finais.append({'asset': asset, 'pf': best_pf, **best_params})

        # Limpeza para proteger o servidor
        del df_5m, df_30m, df_30m_sync, std_30m, mean_30m
        gc.collect()

    except Exception as e:
        print(f"❌ Erro Crítico em {asset}: {e}")

if not resultados_finais:
    print("\n⚠️ Nenhum resultado. Verifique os dados base.")
else:
    print("\n🏆 RANKING TITÃ V6 POR ATIVO:")
    ranking = sorted(resultados_finais, key=lambda x: x['pf'], reverse=True)
    for i, r in enumerate(ranking, 1):
        print(f"{i}. {r['asset']}: Sigma={r['sigma']}, V_Anc={r['v_anc']} -> PF={r['pf']:.3f}")

