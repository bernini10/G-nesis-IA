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

# PONTO ZERO: Busca exclusiva da Sensibilidade (Velocidade do 30m)
# Malha fina de 0.01 até 0.20
SENSITIVITIES = np.round(np.arange(0.01, 0.21, 0.01), 2)
ASSETS = ['ETH', 'SOL', 'BNB', 'ADA', 'XRP', 'LTC', 'LINK', 'BCH', 'DOT', 'DOGE']

print("⚡ GÊNESIS PRO V6: MAPEAMENTO CIRÚRGICO DE SENSIBILIDADE")
print("-" * 70)

resultados = []

for asset in ASSETS:
    f5m = f"/root/data/ohlcv/{asset}_USDT_5m.parquet"
    f30m = f"/root/data/ohlcv/{asset}_USDT_30m.parquet"

    if not os.path.exists(f5m) or not os.path.exists(f30m):
        continue

    try:
        # Carregamento e Física original
        df_30m = pipeline_fisica(pd.read_parquet(f30m))
        df_5m = pipeline_fisica(pd.read_parquet(f5m))
        
        df_30m_sync = df_30m.reindex(df_5m.index, method='ffill')
        df_5m['acceleration'] = df_5m['velocity'].diff()

        std_30m = df_30m_sync['close'].rolling(20).std()
        mean_30m = df_30m_sync['close'].rolling(20).mean()

        best_pf = 0
        best_sens = 0
        best_trades = 0

        # O ETH é o nosso balizador visual para confirmar o sucesso
        with tqdm(total=len(SENSITIVITIES), desc=f"Calibrando {asset}", leave=False) as pbar:
            for sens in SENSITIVITIES:
                
                # CÓPIA EXATA DA LÓGICA TITÃ VALIDADA
                l_ent = (df_5m.close > mean_30m + (std_30m * 0.5)) & (df_30m_sync.velocity > sens) & (df_5m.acceleration > 0)
                l_ext = df_5m.close < mean_30m

                s_ent = (df_5m.close < mean_30m - (std_30m * 0.5)) & (df_30m_sync.velocity < -sens) & (df_5m.acceleration < 0)
                s_ext = df_5m.close > mean_30m

                # Pula iterações que não geram trades para acelerar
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

                # Salvando o melhor resultado viável
                if not pd.isna(res_pf) and not np.isinf(res_pf) and res_pf > best_pf and trades > 100:
                    best_pf = res_pf
                    best_sens = sens
                    best_trades = trades
                
                pbar.update(1)

        if best_pf > 0:
            print(f"✅ {asset:<5} | Sensibilidade Ideal: {best_sens:<4.2f} | PF: {best_pf:.3f} | Trades: {int(best_trades)}")
            resultados.append({'asset': asset, 'sens': best_sens, 'pf': best_pf, 'trades': best_trades})
        else:
            print(f"⚠️ {asset:<5} | Sem convergência de lucro na varredura.")

        del df_5m, df_30m, df_30m_sync, std_30m, mean_30m
        gc.collect()

    except Exception as e:
        print(f"❌ Erro Crítico em {asset}: {e}")

print("\n🏆 ASSINATURA TITÃ: O CÓDIGO FONTE DOS ATIVOS")
ranking = sorted(resultados, key=lambda x: x['pf'], reverse=True)
for i, r in enumerate(ranking, 1):
    print(f"{i}. {r['asset']}: Sensibilidade = {r['sens']:.2f} -> PF = {r['pf']:.3f}")

