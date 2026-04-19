import os
import sys
import pandas as pd
import vectorbt as vbt
import numpy as np
import warnings

sys.path.insert(0, '/root')
from core.physics import pipeline_fisica
warnings.filterwarnings("ignore")

def rodar_backtest_composto_original():
    asset = 'BTC'
    f30 = f'/root/data/ohlcv/{asset}_USDT_30m.parquet'
    f5 = f'/root/data/ohlcv/{asset}_USDT_5m.parquet'

    df_30m = pipeline_fisica(pd.read_parquet(f30))
    df_5m = pipeline_fisica(pd.read_parquet(f5))

    df_30m_sync = df_30m.reindex(df_5m.index, method='ffill')
    df_5m['acceleration'] = df_5m['velocity'].diff()

    std_30m = df_30m_sync['close'].rolling(20).std()
    mean_30m = df_30m_sync['close'].rolling(20).mean()
    
    # Os parâmetros vencedores
    sig = 0.3
    sen = 0.7

    # =========================================================================
    # ESTRATÉGIA TITÃ ORIGINAL (PF 4.281)
    # =========================================================================
    t_l_ent = (df_5m.close > mean_30m + (std_30m * sig)) & (df_30m_sync.velocity > sen) & (df_5m.acceleration > 0)
    t_s_ent = (df_5m.close < mean_30m - (std_30m * sig)) & (df_30m_sync.velocity < -sen) & (df_5m.acceleration < 0)

    # Saída Original Lenta (Sem pular fora cedo)
    t_l_ext = df_5m.close < mean_30m
    t_s_ext = df_5m.close > mean_30m

    # Limpeza
    t_l_ent = t_l_ent & ~t_l_ext
    t_s_ent = t_s_ent & ~t_s_ext

    # Execução com Juros Compostos (init_cash=100, size=1.0)
    pf = vbt.Portfolio.from_signals(
        df_5m.close, 
        entries=t_l_ent, exits=t_l_ext, 
        short_entries=t_s_ent, short_exits=t_s_ext, 
        init_cash=100,
        fees=0.001, 
        freq="5m",
        cash_sharing=True,
        size=1.0, 
        size_type='value'
    )

    stats = pf.stats()
    
    print("🚀 RESULTADO TITÃ ORIGINAL (PF 4.28) - JUROS COMPOSTOS (100% CAPITAL)")
    print("-" * 60)
    print(f"Saldo Inicial:     100.00 USDT")
    print(f"Saldo Final:       {pf.value().iloc[-1]:.2f} USDT")
    print(f"Retorno Total:     {stats['Total Return [%]']:.2f}%")
    print(f"Sharpe Ratio:      {stats['Sharpe Ratio']:.3f}")
    print(f"Max Drawdown:      {stats['Max Drawdown [%]']:.2f}%")
    print(f"Total de Trades:   {int(stats['Total Trades'])}")
    print(f"Win Rate:          {stats['Win Rate [%]']:.2f}%")
    print(f"Profit Factor:     {stats['Profit Factor']:.3f}")
    print("-" * 60)

if __name__ == "__main__":
    rodar_backtest_composto_original()
