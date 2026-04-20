"""
Download dos 25 melhores ativos para expansão do Cruzamento Mágico
Baixa apenas 30m (timeframe do backtest)
"""
import ccxt
import pandas as pd
import time
import os
from concurrent.futures import ThreadPoolExecutor, as_completed

DATA_DIR = '/root/lab_tecnico/data/ohlcv'
START    = '2020-01-01T00:00:00Z'

exchange = ccxt.binance()

NOVOS_ATIVOS = [
    'AVAX/USDT', 'ATOM/USDT', 'NEAR/USDT', 'OP/USDT',   'ARB/USDT',
    'MATIC/USDT','FIL/USDT',  'UNI/USDT',  'AAVE/USDT', 'INJ/USDT',
    'TRX/USDT',  'ETC/USDT',  'APT/USDT',  'SUI/USDT',  'TIA/USDT',
    'WLD/USDT',  'SEI/USDT',  'JTO/USDT',  'PYTH/USDT', 'STRK/USDT',
    'TON/USDT',  'STX/USDT',  'RUNE/USDT', 'FET/USDT',  'IMX/USDT',
]

def download_pair(symbol):
    clean  = symbol.replace('/', '_')
    path   = f'{DATA_DIR}/{clean}_30m.parquet'
    if os.path.exists(path):
        df_ex = pd.read_parquet(path)
        print(f"  SKIP {clean}_30m ({len(df_ex):,} velas já existem)")
        return f"SKIP {clean}"

    all_ohlcv = []
    since = exchange.parse8601(START)
    try:
        while True:
            ohlcv = exchange.fetch_ohlcv(symbol, '30m', since=since, limit=1000)
            if not ohlcv:
                break
            since = ohlcv[-1][0] + 1
            all_ohlcv.extend(ohlcv)
            time.sleep(exchange.rateLimit / 1000)
            if len(ohlcv) < 1000:
                break

        if all_ohlcv:
            df = pd.DataFrame(all_ohlcv, columns=['timestamp','open','high','low','close','volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('timestamp', inplace=True)
            df.to_parquet(path)
            print(f"  OK  {clean}_30m ({len(df):,} velas)")
            return f"OK {clean}"
        return f"VAZIO {clean}"
    except Exception as e:
        print(f"  ERRO {symbol}: {e}")
        return f"ERRO {clean}: {e}"

if __name__ == '__main__':
    os.makedirs(DATA_DIR, exist_ok=True)
    print(f"Baixando {len(NOVOS_ATIVOS)} ativos (30m) desde 2020-01-01...\n")

    resultados = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        futures = {ex.submit(download_pair, s): s for s in NOVOS_ATIVOS}
        for f in as_completed(futures):
            resultados.append(f.result())

    ok   = [r for r in resultados if r.startswith('OK')]
    skip = [r for r in resultados if r.startswith('SKIP')]
    erro = [r for r in resultados if r.startswith('ERRO')]
    print(f"\nResumo: {len(ok)} baixados | {len(skip)} já existiam | {len(erro)} erros")
    if erro:
        for e in erro:
            print(f"  {e}")
    print("\nDownload concluído.")
