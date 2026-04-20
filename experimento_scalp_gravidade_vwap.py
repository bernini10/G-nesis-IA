import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '.')))
import pandas as pd
import vectorbt as vbt
from core.physics import pipeline_fisica

df = pipeline_fisica(pd.read_parquet('data/ohlcv/BTC_USDT_5m.parquet'))
df['acceleration'] = df['velocity'].diff() # Correção: Criando a coluna

vwap = (df['close'] * df['volume']).cumsum() / df['volume'].cumsum()
std = df['close'].rolling(20).std()

entries = (df['close'] < vwap - (std * 2.5)) & (df['acceleration'] > 0)
exits = (df['close'] >= vwap)

pf = vbt.Portfolio.from_signals(df.close, entries, exits, fees=0.001, freq="5m")
print("\n🌌 EXPERIMENTO: GRAVIDADE VWAP")
print(pf.stats())
