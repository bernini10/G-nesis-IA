import os
import sys
import pandas as pd
import vectorbt as vbt
import numpy as np
import warnings

sys.path.insert(0, '/root')
from core.physics import pipeline_fisica
warnings.filterwarnings("ignore")

def rodar_risco_real():
    asset = 'BTC'
    f30 = f'/root/data/ohlcv/{asset}_USDT_30m.parquet'
    f5 = f'/root/data/ohlcv/{asset}_USDT_5m.parquet'

    df_30m = pipeline_fisica(pd.read_parquet(f30))
    df_5m = pipeline_fisica(pd.read_parquet(f5))

    df_30m_sync = df_30m.reindex(df_5m.index, method='ffill')
    df_5m['acceleration'] = df_5m['velocity'].diff()

    std_30m = df_30m_sync['close'].rolling(20).std()
    mean_30m = df_30m_sync['close'].rolling(20).mean()
    
    sig = 0.3
    sen = 0.7

    # =========================================================================
    # ESTRATÉGIA TITÃ ORIGINAL (Gatilhos)
    # =========================================================================
    t_l_ent = (df_5m.close > mean_30m + (std_30m * sig)) & (df_30m_sync.velocity > sen) & (df_5m.acceleration > 0)
    t_s_ent = (df_5m.close < mean_30m - (std_30m * sig)) & (df_30m_sync.velocity < -sen) & (df_5m.acceleration < 0)

    t_l_ext = df_5m.close < mean_30m
    t_s_ext = df_5m.close > mean_30m

    t_l_ent = t_l_ent & ~t_l_ext
    t_s_ent = t_s_ent & ~t_s_ext

    # Motor VectorBT (Gera os sinais limpos)
    pf = vbt.Portfolio.from_signals(
        df_5m.close, 
        entries=t_l_ent, exits=t_l_ext, 
        short_entries=t_s_ent, short_exits=t_s_ext, 
        fees=0.001, 
        freq="5m",
        upon_opposite_entry='ignore',
        upon_dir_conflict='ignore'
    )

    # =========================================================================
    # MOTOR QUANT: GERENCIAMENTO DE RISCO FRACIONÁRIO (40%)
    # =========================================================================
    trade_returns = pd.Series(pf.trades.returns.values)
    
    alocacao = 0.40      # Usando 40% do capital
    alavancagem = 10.0   # 10x de alavancagem
    
    # O impacto de cada trade no saldo TOTAL da conta
    multiplicador_efetivo = alocacao * alavancagem
    retornos_conta = trade_returns * multiplicador_efetivo
    
    # A Bola de Neve Realista (100 USDT)
    saldo_inicial = 100.0
    curva_capital = saldo_inicial * (1 + retornos_conta).cumprod()
    
    saldo_final = curva_capital.iloc[-1] if not curva_capital.empty else saldo_inicial
    retorno_total = ((saldo_final / saldo_inicial) - 1) * 100
    
    picos = curva_capital.cummax()
    drawdowns = (curva_capital - picos) / picos
    max_drawdown = drawdowns.min() * 100 if not drawdowns.empty else 0

    stats = pf.stats()
    
    print("🚀 A BOLA DE NEVE REALISTA: TITÃ ORIGINAL (40% DO SALDO | 10X ALAV.)")
    print("-" * 75)
    print(f"Saldo Inicial:     100.00 USDT")
    print(f"Saldo Final:       {saldo_final:.2f} USDT")
    print(f"Retorno Total:     {retorno_total:.2f}%")
    print(f"Max Drawdown:      {max_drawdown:.2f}%")
    print(f"Total de Trades:   {len(trade_returns)}")
    print(f"Win Rate:          {stats['Win Rate [%]']:.2f}%")
    print(f"Profit Factor:     {stats['Profit Factor']:.3f}")
    print("-" * 75)

if __name__ == "__main__":
    rodar_risco_real()
