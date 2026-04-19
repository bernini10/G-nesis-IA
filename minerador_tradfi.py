import os
import yfinance as yf
import pandas as pd
from datetime import datetime
import warnings

warnings.filterwarnings("ignore")

# Cria o diretório se não existir
os.makedirs('/root/data/ohlcv', exist_ok=True)

def baixar_tradfi():
    # Dicionário de ativos: Ticker do Yahoo -> Nome limpo para os seus arquivos
    ativos = {
        '^GSPC': 'SP500',   # S&P 500 Index
        'GC=F': 'GOLD',     # Ouro (Futuros)
        'CL=F': 'OIL',      # Petróleo Bruto (WTI)
        'EURUSD=X': 'EUR',  # Forex: Euro / Dólar
        'JPY=X': 'JPY'      # Forex: Dólar / Iene
    }

    # Tempos gráficos que a Titã precisa
    # Limites do Yahoo: 5m e 30m só podem puxar os últimos 60 dias.
    timeframes = {
        '5m': '60d',
        '30m': '60d'
    }

    print("⚡ GÊNESIS DATA MINER: INICIANDO EXTRAÇÃO DE MERCADOS TRADICIONAIS (TRADFI)")
    print("-" * 80)

    for ticker, nome in ativos.items():
        print(f"\nBaixando dados para: {nome} ({ticker})")
        
        for tf, periodo in timeframes.items():
            try:
                # Faz o download direto do Yahoo Finance
                df = yf.download(ticker, period=periodo, interval=tf, progress=False)
                
                if df.empty:
                    print(f"  ⚠️ {tf}: Dados não encontrados.")
                    continue

                # O yfinance moderno as vezes retorna multi-index. Vamos limpar isso.
                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = df.columns.get_level_values(0)

                # Padronizando colunas para o estilo Binance que a Titã usa
                df.reset_index(inplace=True)
                df.rename(columns={
                    'Datetime': 'timestamp', 
                    'Date': 'timestamp',
                    'Open': 'open', 
                    'High': 'high', 
                    'Low': 'low', 
                    'Close': 'close', 
                    'Volume': 'volume'
                }, inplace=True)
                
                # O yfinance no TradFi não tem Volume confiavel no Forex, mas a Titã só usa Close
                df = df[['timestamp', 'open', 'high', 'low', 'close', 'volume']]
                df['timestamp'] = pd.to_datetime(df['timestamp'])
                df.set_index('timestamp', inplace=True)

                # Salvando no formato Parquet
                caminho_arquivo = f"/root/data/ohlcv/{nome}_USDT_{tf}.parquet"
                df.to_parquet(caminho_arquivo)
                
                print(f"  ✅ {tf}: Download concluído. {len(df)} velas salvas em {caminho_arquivo}")
                
            except Exception as e:
                print(f"  ❌ Erro ao baixar {tf} para {nome}: {e}")

    print("-" * 80)
    print("⚡ EXTRAÇÃO CONCLUÍDA! Os dados estão prontos para o Ponto Zero.")

if __name__ == "__main__":
    baixar_tradfi()

