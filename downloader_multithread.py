import ccxt
import pandas as pd
import time
import os
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed

# Tenta importar tqdm para a barra de progresso, se não tiver, instala
try:
    from tqdm import tqdm
except ImportError:
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "tqdm"])
    from tqdm import tqdm

exchange = ccxt.binance()

def download_pair(symbol, timeframe):
    clean_symbol = symbol.replace('/', '_')
    filename = f"data/ohlcv/{clean_symbol}_{timeframe}.parquet"
    
    all_ohlcv = []
    start_date = '2022-01-01T00:00:00Z' if timeframe == '1m' else '2020-01-01T00:00:00Z'
    since = exchange.parse8601(start_date)
    
    try:
        while True:
            ohlcv = exchange.fetch_ohlcv(symbol, timeframe, since=since, limit=1000)
            if not ohlcv:
                break
            since = ohlcv[-1][0] + 1
            all_ohlcv.extend(ohlcv)
            time.sleep(exchange.rateLimit / 1000)
            if len(ohlcv) < 1000:
                break
        
        if all_ohlcv:
            df = pd.DataFrame(all_ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('timestamp', inplace=True)
            os.makedirs("data/ohlcv", exist_ok=True)
            df.to_parquet(filename)
            return f"✅ {clean_symbol}_{timeframe} ({len(df)} velas)"
        return f"⚠️ {clean_symbol}_{timeframe} (Sem dados)"
    except Exception as e:
        return f"❌ Erro em {symbol} {timeframe}: {e}"

if __name__ == "__main__":
    assets = ['ETH/USDT', 'SOL/USDT', 'BNB/USDT', 'ADA/USDT', 'XRP/USDT', 
              'LTC/USDT', 'LINK/USDT', 'BCH/USDT', 'DOT/USDT', 'DOGE/USDT']
    timeframes = ['30m', '15m', '5m', '1m']
    
    tasks = [(asset, tf) for asset in assets for tf in timeframes]
    
    print(f"🚀 Iniciando download de {len(tasks)} arquivos com 4 motores...")
    
    results = []
    # A barra de progresso (tqdm) vai gerenciar o buffer visual
    with tqdm(total=len(tasks), desc="Progresso Total", unit="arq") as pbar:
        with ThreadPoolExecutor(max_workers=4) as executor:
            future_to_task = {executor.submit(download_pair, asset, tf): (asset, tf) for asset, tf in tasks}
            
            for future in as_completed(future_to_task):
                res = future.result()
                results.append(res)
                # Escreve o resultado acima da barra sem quebrá-la
                pbar.write(res) 
                pbar.update(1)

    print("\n💎 Relatório Final:")
    for r in sorted(results):
        print(r)
