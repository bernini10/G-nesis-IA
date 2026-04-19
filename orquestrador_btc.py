import os
import sys
import pandas as pd
import vectorbt as vbt
import numpy as np
import warnings
import gc

sys.path.insert(0, '/root')
from core.physics import pipeline_fisica
warnings.filterwarnings("ignore")

def orquestrador_btc():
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

    # CONSTANTES ORIGINAIS DO SEU SETUP CAMPEÃO NO BTC
    sigma = 0.5
    sens = 0.5

    # =========================================================================
    # 1. ESTADO DE QUARENTENA E INÉRCIA (O Caixote)
    # =========================================================================
    in_cage = (df_5m.close <= mean_30m + (std_30m * sigma)) & \
              (df_5m.close >= mean_30m - (std_30m * sigma)) & \
              (df_30m_sync.velocity.abs() <= sens)
    
    quarentena_ok = in_cage.rolling(3).sum() == 3

    # =========================================================================
    # 2. LÓGICA DA TITÃ (Intocável)
    # =========================================================================
    t_l_ent = (df_5m.close > mean_30m + (std_30m * sigma)) & (df_30m_sync.velocity > sens) & (df_5m.acceleration > 0)
    t_s_ent = (df_5m.close < mean_30m - (std_30m * sigma)) & (df_30m_sync.velocity < -sens) & (df_5m.acceleration < 0)

    t_l_ext = df_5m.close < mean_30m
    t_s_ext = df_5m.close > mean_30m

    # =========================================================================
    # 3. LÓGICA DO PÊNDULO (Lateral - Alta Frequência)
    # =========================================================================
    p_l_ent = quarentena_ok & (df_5m.close <= mean_30m - (std_30m * sigma * 0.8)) & (df_5m.acceleration > 0)
    p_s_ent = quarentena_ok & (df_5m.close >= mean_30m + (std_30m * sigma * 0.8)) & (df_5m.acceleration < 0)

    p_l_ext = (df_5m.close >= mean_30m)
    p_s_ext = (df_5m.close <= mean_30m)

    # =========================================================================
    # 4. ORQUESTRADOR MASTER (Limpeza de Conflitos Matemática)
    # =========================================================================
    m_l_ent = t_l_ent | (p_l_ent & ~t_s_ent & ~t_l_ent)
    m_s_ent = t_s_ent | (p_s_ent & ~t_l_ent & ~t_s_ent)
    
    m_l_ext = t_l_ext | p_l_ext
    m_s_ext = t_s_ext | p_s_ext

    # Limpeza blindada: se a estratégia mandar entrar e sair na mesma vela, a saída vence
    m_l_ent = m_l_ent & ~m_l_ext
    m_s_ent = m_s_ent & ~m_s_ext

    # =========================================================================
    # PROCESSAMENTO
    # =========================================================================
    pf_tita = vbt.Portfolio.from_signals(df_5m.close, entries=t_l_ent, exits=t_l_ext, short_entries=t_s_ent, short_exits=t_s_ext, fees=0.001, freq="5m")
    pf_pend = vbt.Portfolio.from_signals(df_5m.close, entries=p_l_ent, exits=p_l_ext, short_entries=p_s_ent, short_exits=p_s_ext, fees=0.001, freq="5m")
    
    # Sem conflict_mode! Vetores já estão limpos.
    pf_mast = vbt.Portfolio.from_signals(df_5m.close, entries=m_l_ent, exits=m_l_ext, short_entries=m_s_ent, short_exits=m_s_ext, fees=0.001, freq="5m")

    print("\n-----------------------------------------------------------------------------------------")
    print(f"{'MÓDULO':<22} | {'PF':<6} | {'TRADES':<8} | {'WIN RATE':<10} | {'RETORNO [%]':<12}")
    print("-----------------------------------------------------------------------------------------")

    def extrair_stats(nome, pf):
        s = pf.stats()
        try:
            pf_val = s['Profit Factor'] if not pd.isna(s['Profit Factor']) else 0
            trades = s['Total Trades'] if not pd.isna(s['Total Trades']) else 0
            win = s['Win Rate [%]'] if not pd.isna(s['Win Rate [%]']) else 0
            ret = s['Total Return [%]'] if not pd.isna(s['Total Return [%]']) else 0
            print(f"{nome:<22} | {pf_val:<6.2f} | {trades:<8} | {win:<8.2f}% | {ret:<12.2f}%")
        except:
            print(f"{nome:<22} | Erro no cálculo (Possível 0 trades)")

    extrair_stats("1. TITÃ (Rompimento)", pf_tita)
    extrair_stats("2. PÊNDULO (Lateral)", pf_pend)
    extrair_stats("3. MASTER (Híbrido)", pf_mast)
    print("-----------------------------------------------------------------------------------------")
    
    del df_5m, df_30m, df_30m_sync
    gc.collect()

if __name__ == "__main__":
    print("⚡ ORQUESTRADOR QUÂNTICO: INICIANDO TESTE NO BTC")
    orquestrador_btc()

