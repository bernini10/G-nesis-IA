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

# ====================================================================
# VARREDURA TOTAL: Testando dezenas de combinações por ativo
# ====================================================================
# Sigma (Multiplicador do Desvio Padrão): de 0.1 até 2.5
SIGMAS = np.arange(0.1, 2.6, 0.2) 
# V_Anc (Força mínima da tendência no 30m): de 0.0 (apenas direcional) até 1.0
VEL_ANCORAS = np.arange(0.0, 1.1, 0.1)

ASSETS = ['ETH', 'SOL', 'BNB', 'ADA', 'XRP', 'LTC', 'LINK', 'BCH', 'DOT', 'DOGE']

print("⚡ GÊNESIS PRO V6: MAPEAMENTO DO SIGMA PERFEITO (BRUTE FORCE)")
print("-" * 75)

for asset in ASSETS:
    f5m = f"/root/data/ohlcv/{asset}_USDT_5m.parquet"
    f30m = f"/root/data/ohlcv/{asset}_USDT_30m.parquet"

    if not os.path.exists(f5m) or not os.path.exists(f30m):
        continue

    try:
        df_30m = pipeline_fisica(pd.read_parquet(f30m))
        df_5m = pipeline_fisica(pd.read_parquet(f5m))

        # Correção de alinhamento de índice
        df_30m_sync = df_30m.reindex(df_5m.index).ffill()
        df_5m['acceleration'] = df_5m['velocity'].diff()

        std_30m = df_30m_sync['close'].rolling(20).std()
        mean_30m = df_30m_sync['close'].rolling(20).mean()

        best_pf = 0
        best_params = None

        # Criação de todas as combinações possíveis
        combos = [(round(s, 2), round(v, 2)) for s in SIGMAS for v in VEL_ANCORAS]

        with tqdm(total=len(combos), desc=f"Mapeando {asset}", leave=False) as pbar:
            for sigma, v_anc in combos:
                
                # Lógica Titã V6 original e intacta
                l_ent = (df_5m.close > mean_30m + (std_30m * sigma)) & \
                        (df_30m_sync.velocity > v_anc) & \
                        (df_5m.acceleration > 0)
                l_ext = df_5m.close < mean_30m

                s_ent = (df_5m.close < mean_30m - (std_30m * sigma)) & \
                        (df_30m_sync.velocity < -v_anc) & \
                        (df_5m.acceleration < 0)
                s_ext = df_5m.close > mean_30m

                # Se essa combinação for tão restrita que gera 0 trades, pula para economizar CPU
                if not l_ent.any() and not s_ent.any():
                    pbar.update(1)
                    continue

                pf = vbt.Portfolio.from_signals(
                    df_5m.close,
                    entries=l_ent, exits=l_ext,
                    short_entries=s_ent, short_exits=s_ext,
                    fees=0.001, freq="5m"
                )

                stats = pf.stats()
                res_pf = stats['Profit Factor']
                trades = stats['Total Trades']

                # Mínimo de 50 trades para validar o Setup como viável
                if not pd.isna(res_pf) and not np.isinf(res_pf) and res_pf > best_pf and trades >= 50:
                    best_pf = res_pf
                    best_params = (sigma, v_anc, trades)
                
                pbar.update(1)

        if best_pf > 0:
            print(f"✅ {asset:<5} | Melhor Sigma: {best_params[0]:<4.2f} | V_Anc: {best_params[1]:<4.2f} | PF: {best_pf:.3f} | Trades: {int(best_params[2])}")
        else:
            print(f"⚠️ {asset:<5} | Sem configuração lucrativa na varredura.")

        del df_5m, df_30m, df_30m_sync, std_30m, mean_30m
        gc.collect()

    except Exception as e:
        print(f"❌ Erro Crítico em {asset}: {e}")

