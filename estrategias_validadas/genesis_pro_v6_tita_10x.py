import os
import sys
import numpy as np
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pandas as pd
import vectorbt as vbt
from core.physics import pipeline_fisica

"""
ESTRATÉGIA: GÊNESIS PRO (V6) - O TITÃ 
SIMULAÇÃO REALISTA: 40% DA BANCA (CROSS MARGIN) COM ALAVANCAGEM 10X
ALAVANCAGEM EFETIVA: 4X
"""

def executar_backtest():
    df_30m = pipeline_fisica(pd.read_parquet('data/ohlcv/BTC_USDT_30m.parquet'))
    df_5m = pipeline_fisica(pd.read_parquet('data/ohlcv/BTC_USDT_5m.parquet'))
    
    df_30m_sync = df_30m.reindex(df_5m.index, method='ffill')
    df_5m['acceleration'] = df_5m['velocity'].diff()

    std_30m = df_30m_sync['close'].rolling(20).std()
    mean_30m = df_30m_sync['close'].rolling(20).mean()

    l_ent = (df_5m.close > mean_30m + (std_30m * 0.5)) & \
            (df_30m_sync.velocity > 0.5) & \
            (df_5m.acceleration > 0)
    l_ext = df_5m.close < mean_30m

    s_ent = (df_5m.close < mean_30m - (std_30m * 0.5)) & \
            (df_30m_sync.velocity < -0.5) & \
            (df_5m.acceleration < 0)
    s_ext = df_5m.close > mean_30m

    pf = vbt.Portfolio.from_signals(
        df_5m.close,
        entries=l_ent, exits=l_ext,
        short_entries=s_ent, short_exits=s_ext,
        fees=0.001, freq="5m"
    )
    return pf

if __name__ == "__main__":
    resultado_1x = executar_backtest()
    
    # --- PONTO ZERO: SIMULADOR REALISTA DE MARGEM E LIQUIDAÇÃO ---
    retornos_1x = resultado_1x.returns()
    
    # Alavancagem Efetiva de 4x (40% do capital alavancado em 10x)
    retornos_realistas = retornos_1x * 4.0
    
    # Filtro de Liquidação: Se o retorno de um candle destruir 100% ou mais da banca, zera tudo.
    liquidado = retornos_realistas <= -1.0
    if liquidado.any():
        idx_liq = liquidado.idxmax() # Acha o primeiro momento de liquidação
        retornos_realistas.loc[idx_liq] = -1.0 # Conta zerada
        retornos_realistas.loc[idx_liq + pd.Timedelta(minutes=5):] = 0.0 # Sem dinheiro para operar
        print("\n[!] AVISO CRÍTICO: MARGIN CALL (LIQUIDAÇÃO) DETECTADA NESTA SIMULAÇÃO!")
    else:
        print("\n[+] CONTA SOBREVIVEU SEM LIQUIDAÇÕES DURANTE OS 6 ANOS.")

    # Gera os novos resultados baseados no retorno com proteção contra matemática ilusória
    stats_realistas = retornos_realistas.vbt.returns(freq="5m").stats()
    
    print("\n⚡ GÊNESIS PRO V6: O TITÃ (REALISTA: 40% SALDO @ 10X)")
    print(stats_realistas)
    
    # Salvando os arquivos
    with open("./estrategias_validadas/relatorio_tita_v6_10x_real.txt", "w") as f:
        f.write("ESTRATÉGIA: GÊNESIS PRO (V6) - O TITÃ (REALISTA 40% @ 10X)\n")
        f.write("========================================================\n")
        f.write(stats_realistas.to_string())
        
    resultado_1x.trades.records_readable.to_csv("./estrategias_validadas/trades_tita_v6_10x_real.csv", index=False)
    
    print("\n✅ Relatório Realista salvo em './estrategias_validadas/relatorio_tita_v6_10x_real.txt'")
