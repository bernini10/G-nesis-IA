import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '.')))
import pandas as pd
import vectorbt as vbt
from core.physics import pipeline_fisica

df = pipeline_fisica(pd.read_parquet('data/ohlcv/BTC_USDT_5m.parquet'))
df['acceleration'] = df['velocity'].diff() # Correção: Criando a coluna

vol_avg = df['volume'].rolling(20).mean()
vol_spike = df['volume'] > (vol_avg * 3)

entries = vol_spike & (df['velocity'] > 0.5) & (df['acceleration'] > 0)
exits = (df['velocity'] < 0)

pf = vbt.Portfolio.from_signals(df.close, entries, exits, fees=0.001, freq="5m")
print("\n🚀 EXPERIMENTO: DISTORÇÃO DE VOLUME")
print(pf.stats())
