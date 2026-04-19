import ccxt
import pandas as pd
import time
import sys
import argparse
import os

exchange = ccxt.binance()

def download_pair(symbol, timeframe):
    print(f"📡 Baixando {symbol} no timeframe {timeframe}...")
    all_ohlcv = []
    since = exchange.parse8601('2020-01-01T00:00:00Z')
    
    while True:
        try:
            ohlcv = exchange.fetch_ohlcv(symbol, timeframe, since=since, limit=1000)
            if not ohlcv:
                break
            since = ohlcv[-1][0] + 1
            all_ohlcv.extend(ohlcv)
            time.sleep(exchange.rateLimit / 1000)
            if len(ohlcv) < 1000:
                break
        except Exception as e:
            print(f"⚠️ Erro na API: {e}")
            break

    if not all_ohlcv:
        print(f"❌ Falha: Sem dados para {symbol}")
        return

    df = pd.DataFrame(all_ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df.set_index('timestamp', inplace=True)
    
    filename = f"data/ohlcv/{symbol.replace('/', '_')}_{timeframe}.parquet"
    os.makedirs("data/ohlcv", exist_ok=True)
    
    df.to_parquet(filename)
    print(f"✅ Integro e Salvo: {filename} ({len(df)} velas)")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--symbol", required=True)
    parser.add_argument("--interval", required=True)
    args = parser.parse_args()
    download_pair(args.symbol.replace('_', '/'), args.interval)
