import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '.')))
import pandas as pd
import vectorbt as vbt
from core.physics import pipeline_fisica

df = pipeline_fisica(pd.read_parquet('data/ohlcv/BTC_USDT_5m.parquet'))
df['acceleration'] = df['velocity'].diff() # Correção: Criando a coluna

bb_range = vbt.BBANDS.run(df.close).bandwidth
vácuo = bb_range < bb_range.rolling(100).quantile(0.2)

entries = vácuo & (df['acceleration'].abs() > 0.1)
exits = df['acceleration'].diff().abs() > 0.5 

pf = vbt.Portfolio.from_signals(df.close, entries, exits, fees=0.001, freq="5m")
print("\n🔥 EXPERIMENTO: ENTROPIA TERMÔDINAMICA")
print(pf.stats())
