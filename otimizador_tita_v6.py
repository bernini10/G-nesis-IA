import os
import sys
import pandas as pd
import vectorbt as vbt
import numpy as np
import warnings
import gc

# 1. PONTO ZERO: Força a raiz para achar a sua pipeline_fisica original
sys.path.insert(0, '/root')
from core.physics import pipeline_fisica
warnings.filterwarnings("ignore")

SIGMAS = [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 1.0]
VEL_ANCORAS = [0.3, 0.5, 0.7, 1.0]
ASSETS = ['ETH', 'SOL', 'BNB', 'ADA', 'XRP', 'LTC', 'LINK', 'BCH', 'DOT', 'DOGE']

print("⚡ GÊNESIS PRO V6: O TITÃ (MOTOR DE OTIMIZAÇÃO E RAIO-X)")
print("-" * 75)

for asset in ASSETS:
    f5m = f"/root/data/ohlcv/{asset}_USDT_5m.parquet"
    f30m = f"/root/data/ohlcv/{asset}_USDT_30m.parquet"

    if not os.path.exists(f5m) or not os.path.exists(f30m):
        print(f"⚠️ {asset}: Arquivo não encontrado.")
        continue

    try:
        # 2. Carregamento Exato da sua lógica
        df_30m = pipeline_fisica(pd.read_parquet(f30m))
        df_5m = pipeline_fisica(pd.read_parquet(f5m))
        
        # RAIO-X: Verifica se leu os dados corretamente
        if len(df_5m) == 0:
            print(f"❌ {asset}: Arquivo lido, mas está vazio.")
            continue

        # 3. Sincronização e Aceleração (Sua Lógica)
        df_30m_sync = df_30m.reindex(df_5m.index, method='ffill')
        df_5m['acceleration'] = df_5m['velocity'].diff()

        # 4. Barreiras (Sua Lógica)
        std_30m = df_30m_sync['close'].rolling(20).std()
        mean_30m = df_30m_sync['close'].rolling(20).mean()

        best_pf = 0
        best_params = None
        sinais_referencia = 0

        # Loop de busca do melhor Sigma
        for sigma in SIGMAS:
            for v_anc in VEL_ANCORAS:
                
                # ===================================================
                # LÓGICA DE SIMETRIA TOTAL - CÓPIA EXATA DOS SEUS ARQUIVOS
                # ===================================================
                l_ent = (df_5m.close > mean_30m + (std_30m * sigma)) & \
                        (df_30m_sync.velocity > v_anc) & \
                        (df_5m.acceleration > 0)
                l_ext = df_5m.close < mean_30m

                s_ent = (df_5m.close < mean_30m - (std_30m * sigma)) & \
                        (df_30m_sync.velocity < -v_anc) & \
                        (df_5m.acceleration < 0)
                s_ext = df_5m.close > mean_30m
                # ===================================================

                sinais_totais = l_ent.sum() + s_ent.sum()
                
                # Guarda quantos sinais ele gera na configuração padrão (0.5 / 0.5) para diagnóstico
                if sigma == 0.5 and v_anc == 0.5:
                    sinais_referencia = sinais_totais

                if sinais_totais == 0:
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

                # Reduzi o filtro mínimo para 50 trades, pois a Titã é muito seletiva
                if not pd.isna(res_pf) and not np.isinf(res_pf) and res_pf > best_pf and trades >= 50:
                    best_pf = res_pf
                    best_params = (sigma, v_anc, trades)

        # 5. Diagnóstico Final por Ativo
        if best_pf > 0:
            print(f"✅ {asset:<5} | Melhor Sigma: {best_params[0]:<4.1f} | V_Anc: {best_params[1]:<4.1f} | PF: {best_pf:.3f} | Trades: {int(best_params[2])}")
        else:
            print(f"⚠️ {asset:<5} | Muito restrito para dar lucro. Trades teóricos c/ Sigma 0.5: {sinais_referencia}")

        del df_5m, df_30m, df_30m_sync
        gc.collect()

    except Exception as e:
        print(f"❌ Erro Crítico em {asset}: Ocorreu um problema na física - {e}")

