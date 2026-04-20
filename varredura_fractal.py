import os
import pandas as pd
import vectorbt as vbt
import numpy as np

# Configuração Ponto Zero (Mesmas métricas do BTC)
V_LIM = 1.2
VOL_M = 1.2
ASSETS = ['ETH', 'SOL', 'BNB', 'ADA', 'XRP', 'LTC', 'LINK', 'BCH', 'DOT', 'DOGE']
DATA_DIR = 'data/ohlcv'

def pipeline_fisica(df):
    # Cálculo da Velocidade (Mudança Percentual Logarítmica)
    df['velocity'] = np.log(df['close'] / df['close'].shift(1)) * 100
    # Cálculo da Aceleração (Mudança da Velocidade)
    df['acceleration'] = df['velocity'] - df['velocity'].shift(1)
    return df

results = []

print(f"\n{'ATIVO':<10} | {'PF':<8} | {'TRADES':<8} | {'RETORNO %':<10} | {'WIN RATE'}")
print("-" * 65)

for asset in ASSETS:
    try:
        # Carregamento dos dados Parquet
        f1m = f"{DATA_DIR}/{asset}_USDT_1m.parquet"
        f5m = f"{DATA_DIR}/{asset}_USDT_5m.parquet"
        f15m = f"{DATA_DIR}/{asset}_USDT_15m.parquet"

        if not all(os.path.exists(f) for f in [f1m, f5m, f15m]):
            continue

        df1m = pd.read_parquet(f1m)
        df5m = pd.read_parquet(f5m)
        df15m = pd.read_parquet(f15m)

        # Cálculo da Física (Velocidade e Aceleração)
        df1m = pipeline_fisica(df1m)
        df5m = pipeline_fisica(df5m)
        df15m = pipeline_fisica(df15m)
        
        # Média Móvel de Volume (Massa)
        df1m['vol_avg'] = df1m['volume'].rolling(10).mean()

        # Alinhamento Fractal (Sincronizando TFs maiores com o 1m)
        v1 = df1m['velocity']
        v5 = df5m['velocity'].reindex(v1.index, method='ffill')
        v15 = df15m['velocity'].reindex(v1.index, method='ffill')
        
        vol1 = df1m['volume']
        vol_avg = df1m['vol_avg']
        close = df1m['close']

        # Lógica da Singularidade (Simétrica: Long & Short)
        entries_l = (v1 > V_LIM) & (v5 > V_LIM) & (v15 > V_LIM) & (vol1 > vol_avg * VOL_M)
        exits_l = (v1 < 0) | (v5 < V_LIM * 0.4)
        
        entries_s = (v1 < -V_LIM) & (v5 < -V_LIM) & (v15 < -V_LIM) & (vol1 > vol_avg * VOL_M)
        exits_s = (v1 > 0) | (v5 > -V_LIM * 0.4)

        # Backtest com taxas (0.1% por ordem)
        pf_backtest = vbt.Portfolio.from_signals(
            close, 
            entries=entries_l, exits=exits_l, 
            short_entries=entries_s, short_exits=exits_s, 
            fees=0.001, freq="1m"
        )

        stats = pf_backtest.stats()
        
        # Guardar resultados se houver trades
        if stats['Total Trades'] > 0:
            res = {
                'Ativo': asset,
                'PF': stats['Profit Factor'],
                'Trades': stats['Total Trades'],
                'Return': stats['Total Return [%]'],
                'WinRate': stats['Win Rate [%]']
            }
            results.append(res)
            print(f"{asset:<10} | {res['PF']:<8.3f} | {res['Trades']:<8} | {res['Return']:<10.2f}% | {res['WinRate']:.2f}%")

    except Exception as e:
        print(f"❌ Erro ao processar {asset}: {e}")

# Relatório Final Ordenado por Eficiência
print("\n🏆 RANKING FINAL DE EFICIÊNCIA (POR PROFIT FACTOR):")
ranking = sorted(results, key=lambda x: (x['PF'] if not np.isinf(x['PF']) else 0), reverse=True)
for i, r in enumerate(ranking, 1):
    print(f"{i}. {r['Ativo']}: PF = {r['PF']:.3f} | Retorno = {r['Return']:.2f}% | Trades = {r['Trades']}")

