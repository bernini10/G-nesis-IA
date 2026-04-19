import os
import pandas as pd
import vectorbt as vbt
import numpy as np
import warnings
import gc
from tqdm import tqdm

# Importação da sua física original
from core.physics import pipeline_fisica

warnings.filterwarnings("ignore")

# Matriz de Busca para a Titã
SIGMAS = [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 1.0] # Multiplicador do STD
VEL_ANCORAS = [0.3, 0.5, 0.7, 1.0]           # Filtro de Vel do 30m
ASSETS = ['ETH', 'SOL', 'BNB', 'ADA', 'XRP', 'LTC', 'LINK', 'BCH', 'DOT', 'DOGE']
DATA_DIR = 'data/ohlcv'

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

        # 1. Carregar bases usando sua pipeline_fisica
        df_5m = pipeline_fisica(pd.read_parquet(f5m))
        df_30m = pipeline_fisica(pd.read_parquet(f30m))

        # 2. Sincronização e Aceleração
        df_30m_sync = df_30m.reindex(df_5m.index, method='ffill')
        df_5m['acceleration'] = df_5m['velocity'].diff()

        # Barreiras de 30m
        std_30m = df_30m_sync['close'].rolling(20).std()
        mean_30m = df_30m_sync['close'].rolling(20).mean()

        best_pf = 0
        best_params = {}

        # Loop de Otimização
        for sigma in SIGMAS:
            for v_anc in VEL_ANCORAS:
                # LÓGICA ORIGINAL TITÃ V6
                l_ent = (df_5m.close > mean_30m + (std_30m * sigma)) & \
                        (df_30m_sync.velocity > v_anc) & \
                        (df_5m.acceleration > 0)
                l_ext = df_5m.close < mean_30m

                s_ent = (df_5m.close < mean_30m - (std_30m * sigma)) & \
                        (df_30m_sync.velocity < -v_anc) & \
                        (df_5m.acceleration < 0)
                s_ext = df_5m.close > mean_30m

                pf = vbt.Portfolio.from_signals(
                    df_5m.close,
                    entries=l_ent, exits=l_ext,
                    short_entries=s_ent, short_exits=s_ext,
                    fees=0.001, freq="5m"
                )

                res_pf = pf.stats()['Profit Factor']
                trades = pf.stats()['Total Trades']

                if not np.isinf(res_pf) and res_pf > best_pf and trades > 100:
                    best_pf = res_pf
                    best_params = {'sigma': sigma, 'v_anc': v_anc, 'trades': trades}

        if best_pf > 0:
            print(f"{asset:<8} | {best_params['sigma']:<6.1f} | {best_params['v_anc']:<6.1f} | {best_pf:<8.3f} | {int(best_params['trades'])}")
            resultados_finais.append({'asset': asset, 'pf': best_pf, **best_params})

        del df_5m, df_30m, df_30m_sync, std_30m, mean_30m
        gc.collect()

    except Exception as e:
        print(f"❌ Erro em {asset}: {e}")

print("\n🏆 RANKING TITÃ V6 POR ATIVO:")
ranking = sorted(resultados_finais, key=lambda x: x['pf'], reverse=True)
for i, r in enumerate(ranking, 1):
    print(f"{i}. {r['asset']}: Sigma={r['sigma']}, V_Anc={r['v_anc']} -> PF={r['pf']:.3f}")

