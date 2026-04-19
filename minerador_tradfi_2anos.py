import os
import yfinance as yf
import pandas as pd
from datetime import datetime
import warnings

warnings.filterwarnings("ignore")
os.makedirs('/root/data/ohlcv', exist_ok=True)

def baixar_maximo_gratis():
    ativos = {
        '^GSPC': 'SP500',
        'GC=F': 'GOLD',
        'CL=F': 'OIL'
    }

    print("⚡ GÊNESIS DATA MINER: HACKEANDO O LIMITE MÁXIMO DO YAHOO")
    print("-" * 80)

    for ticker, nome in ativos.items():
        print(f"\nBaixando histórico macro para: {nome}")
        
        # 1. BAIXANDO 2 ANOS DE 1 HORA (Limite Máximo Intradiário)
        try:
            print("  -> Extraindo últimos 730 dias (Velas de 1 Hora)...")
            df_1h = yf.download(ticker, period="730d", interval="1h", progress=False)
            
            if not df_1h.empty:
                if isinstance(df_1h.columns, pd.MultiIndex):
                    df_1h.columns = df_1h.columns.get_level_values(0)

                df_1h.reset_index(inplace=True)
                df_1h.rename(columns={'Datetime': 'timestamp', 'Date': 'timestamp', 'Open': 'open', 'High': 'high', 'Low': 'low', 'Close': 'close', 'Volume': 'volume'}, inplace=True)
                df_1h = df_1h[['timestamp', 'open', 'high', 'low', 'close', 'volume']]
                df_1h['timestamp'] = pd.to_datetime(df_1h['timestamp'], utc=True)
                df_1h.set_index('timestamp', inplace=True)
                
                df_1h.to_parquet(f"/root/data/ohlcv/{nome}_USDT_1h.parquet")
                print(f"  ✅ 1H Salvo: {len(df_1h)} velas.")
        except Exception as e:
            print(f"  ❌ Erro no 1H: {e}")

        # 2. BAIXANDO HISTÓRICO ILIMITADO DIÁRIO (Para servir de Âncora)
        try:
            print("  -> Extraindo dados Diários (Máximo Histórico)...")
            # Baixando 5 anos para garantir espaço de sobra
            df_1d = yf.download(ticker, period="5y", interval="1d", progress=False)
            
            if not df_1d.empty:
                if isinstance(df_1d.columns, pd.MultiIndex):
                    df_1d.columns = df_1d.columns.get_level_values(0)

                df_1d.reset_index(inplace=True)
                df_1d.rename(columns={'Datetime': 'timestamp', 'Date': 'timestamp', 'Open': 'open', 'High': 'high', 'Low': 'low', 'Close': 'close', 'Volume': 'volume'}, inplace=True)
                df_1d = df_1d[['timestamp', 'open', 'high', 'low', 'close', 'volume']]
                df_1d['timestamp'] = pd.to_datetime(df_1d['timestamp'], utc=True)
                df_1d.set_index('timestamp', inplace=True)
                
                df_1d.to_parquet(f"/root/data/ohlcv/{nome}_USDT_1d.parquet")
                print(f"  ✅ 1D Salvo: {len(df_1d)} velas (Aprox. 5 anos de dias úteis).")
        except Exception as e:
            print(f"  ❌ Erro no 1D: {e}")

    print("-" * 80)
    print("⚡ EXTRAÇÃO CONCLUÍDA! Você agora tem 2 anos de dados intradiários e 5 anos de dados diários.")

if __name__ == "__main__":
    baixar_maximo_gratis()

