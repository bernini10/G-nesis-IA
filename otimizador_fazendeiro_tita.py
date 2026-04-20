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

def varredura_fazendeiro():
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

    # Base da Titã original
    sigma_tita = 0.5
    sens_tita = 0.5 

    # =========================================================================
    # LÓGICA BASE DA TITÃ (O Portfólio Core)
    # =========================================================================
    t_l_ent = (df_5m.close > mean_30m + (std_30m * sigma_tita)) & (df_30m_sync.velocity > sens_tita) & (df_5m.acceleration > 0)
    t_s_ent = (df_5m.close < mean_30m - (std_30m * sigma_tita)) & (df_30m_sync.velocity < -sens_tita) & (df_5m.acceleration < 0)
    t_l_ext = df_5m.close < mean_30m
    t_s_ext = df_5m.close > mean_30m

    # Rastreamento de Estado (Para o Fazendeiro saber que a Titã está viva)
    sinal = pd.Series(0, index=df_5m.index)
    sinal.loc[t_l_ent] = 1
    sinal.loc[t_l_ext] = 0
    in_long = sinal.replace(0, np.nan).ffill().fillna(0) == 1

    sinal_s = pd.Series(0, index=df_5m.index)
    sinal_s.loc[t_s_ent] = -1
    sinal_s.loc[t_s_ext] = 0
    in_short = sinal_s.replace(0, np.nan).ffill().fillna(0) == -1

    # =========================================================================
    # VARIÁVEIS DO FAZENDEIRO
    # =========================================================================
    CEIL_SIGMAS = [0.8, 1.2, 1.6, 2.0]
    FLOOR_SIGMAS = [0.1, 0.3, 0.6]
    GRID_WEIGHTS = [0.3, 0.5, 0.7]

    resultados = []
    
    pf_core = vbt.Portfolio.from_signals(df_5m.close, entries=t_l_ent, exits=t_l_ext, short_entries=t_s_ent, short_exits=t_s_ext, fees=0.001, freq="5m")
    
    # CORREÇÃO AQUI: .values extrai o array numpy puro para matemática
    pnl_core = pf_core.trades.pnl.values 
    gp_core = pnl_core[pnl_core > 0].sum() if len(pnl_core[pnl_core > 0]) > 0 else 0
    gl_core = abs(pnl_core[pnl_core < 0].sum()) if len(pnl_core[pnl_core < 0]) > 0 else 1
    pf_base_val = gp_core / gl_core if gl_core > 0 else 0

    print(f"⚡ TITÃ BASE PURA (Sem Parciais): PF = {pf_base_val:.3f} | Trades = {len(pnl_core)}")
    print("⚡ GÊNESIS: INICIANDO OTIMIZAÇÃO DE REALIZAÇÃO PARCIAL (O FAZENDEIRO)")
    print("-" * 80)

    for ceil in CEIL_SIGMAS:
        for floor in FLOOR_SIGMAS:
            if floor >= ceil: continue
            
            grid_l_ext = in_long & (df_5m.close >= mean_30m + (std_30m * ceil)) & (df_5m.acceleration <= 0)
            grid_l_ent = in_long & (df_5m.close <= mean_30m + (std_30m * floor)) & (df_30m_sync.velocity > 0)
            
            grid_s_ext = in_short & (df_5m.close <= mean_30m - (std_30m * ceil)) & (df_5m.acceleration >= 0)
            grid_s_ent = in_short & (df_5m.close >= mean_30m - (std_30m * floor)) & (df_30m_sync.velocity < 0)

            g_l_ent = t_l_ent | grid_l_ent
            g_l_ext = t_l_ext | grid_l_ext
            g_s_ent = t_s_ent | grid_s_ent
            g_s_ext = t_s_ext | grid_s_ext

            g_l_ent = g_l_ent & ~g_l_ext
            g_s_ent = g_s_ent & ~g_s_ext

            pf_grid = vbt.Portfolio.from_signals(df_5m.close, entries=g_l_ent, exits=g_l_ext, short_entries=g_s_ent, short_exits=g_s_ext, fees=0.001, freq="5m")
            
            # CORREÇÃO AQUI TAMBÉM: .values
            pnl_grid = pf_grid.trades.pnl.values
            gp_grid = pnl_grid[pnl_grid > 0].sum() if len(pnl_grid[pnl_grid > 0]) > 0 else 0
            gl_grid = abs(pnl_grid[pnl_grid < 0].sum()) if len(pnl_grid[pnl_grid < 0]) > 0 else 1

            for pct in GRID_WEIGHTS:
                core_pct = 1.0 - pct
                
                total_gp = (gp_core * core_pct) + (gp_grid * pct)
                total_gl = (gl_core * core_pct) + (gl_grid * pct)
                
                blended_pf = total_gp / total_gl if total_gl > 0 else 0
                
                if blended_pf > pf_base_val:
                    resultados.append({
                        'pct': pct * 100, 'ceil': ceil, 'floor': floor, 
                        'pf': blended_pf, 'trades': len(pnl_grid)
                    })

    if resultados:
        print(f"{'PARCIAL (%)':<12} | {'TETO (Σ)':<10} | {'BASE (Σ)':<10} | {'PF NOVO':<8} | {'TRADES TOTAIS'}")
        print("-" * 80)
        ranking = sorted(resultados, key=lambda x: x['pf'], reverse=True)[:15]
        for r in ranking:
            print(f"Vende {r['pct']:<5.0f}% | {r['ceil']:<10.1f} | {r['floor']:<10.1f} | {r['pf']:<8.3f} | {r['trades']}")
    else:
        print("⚠️ Nenhuma combinação de Parciais superou o lucro de simplesmente segurar a Titã 100%. O Backtest mostra que a tendência deve correr.")

if __name__ == "__main__":
    varredura_fazendeiro()

