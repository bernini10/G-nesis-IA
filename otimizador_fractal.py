import os
import pandas as pd
import vectorbt as vbt
import numpy as np
import warnings
import gc
from tqdm import tqdm

warnings.filterwarnings("ignore")

# PONTO ZERO: Mesma matriz, nova gestão de memória
V_LIMS = [0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2]
VOL_MS = [1.0, 1.2, 1.5, 1.8, 2.0]
ASSETS = ['ETH', 'SOL', 'BNB', 'ADA', 'XRP', 'LTC', 'LINK', 'BCH', 'DOT', 'DOGE']
DATA_DIR = 'data/ohlcv'

def pipeline_fisica_leve(df):
    # Cálculo enxuto usando np.log
    df['velocity'] = np.log(df['close'] / df['close'].shift(1)) * 100
    return df

print("🚀 INICIANDO BRUTE FORCE FRACTAL (MODO LOW-RAM)")
melhores_resultados = []

for asset in ASSETS:
    print(f"\n⚙️ Analisando Matriz de {asset}...")
    try:
        f1m = f"{DATA_DIR}/{asset}_USDT_1m.parquet"
        f5m = f"{DATA_DIR}/{asset}_USDT_5m.parquet"
        f15m = f"{DATA_DIR}/{asset}_USDT_15m.parquet"

        if not all(os.path.exists(f) for f in [f1m, f5m, f15m]):
            print(f"⚠️ {asset} ignorado (arquivos faltando).")
            continue

        # CIRURGIA 1: Carrega apenas colunas necessárias e converte para float32 (muito mais leve)
        df1m = pd.read_parquet(f1m, columns=['close', 'volume']).astype('float32')
        df5m = pd.read_parquet(f5m, columns=['close']).astype('float32')
        df15m = pd.read_parquet(f15m, columns=['close']).astype('float32')

        df1m = pipeline_fisica_leve(df1m)
        df5m = pipeline_fisica_leve(df5m)
        df15m = pipeline_fisica_leve(df15m)
        
        df1m['vol_avg'] = df1m['volume'].rolling(10).mean()

        v1 = df1m['velocity']
        v5 = df5m['velocity'].reindex(v1.index, method='ffill')
        v15 = df15m['velocity'].reindex(v1.index, method='ffill')
        
        vol1 = df1m['volume']
        vol_avg = df1m['vol_avg']
        close = df1m['close']

        # CIRURGIA 2: Destrói os DataFrames originais da RAM antes de iniciar os backtests
        del df1m, df5m, df15m
        gc.collect()

        best_pf = 0
        best_stats = None
        best_params = {}

        combos = [(v, vol) for v in V_LIMS for vol in VOL_MS]
        
        # CIRURGIA 3: Barra de Progresso interna para mostrar que não travou
        with tqdm(total=len(combos), desc=f"Testando {asset}", leave=False) as pbar:
            for v_lim, vol_m in combos:
                
                entries_l = (v1 > v_lim) & (v5 > v_lim) & (v15 > v_lim) & (vol1 > vol_avg * vol_m)
                exits_l = (v1 < 0) | (v5 < v_lim * 0.4)
                
                entries_s = (v1 < -v_lim) & (v5 < -v_lim) & (v15 < -v_lim) & (vol1 > vol_avg * vol_m)
                exits_s = (v1 > 0) | (v5 > -v_lim * 0.4)

                pf_backtest = vbt.Portfolio.from_signals(
                    close, 
                    entries=entries_l, exits=exits_l, 
                    short_entries=entries_s, short_exits=exits_s, 
                    fees=0.001, freq="1m"
                )

                stats = pf_backtest.stats()
                pf = stats['Profit Factor']
                trades = stats['Total Trades']
                
                if not np.isinf(pf) and pf > best_pf and trades > 50:
                    best_pf = pf
                    best_stats = stats
                    best_params = {'v': v_lim, 'vol': vol_m}

                # Limpa a RAM apagando os resultados da iteração passada
                del entries_l, exits_l, entries_s, exits_s, pf_backtest
                gc.collect()
                
                pbar.update(1)

        # Imprime o Campeão do Ativo assim que a barra chega a 100%
        if best_stats is not None:
            res = {
                'Ativo': asset, 'PF': best_pf, 'Trades': best_stats['Total Trades'],
                'Return': best_stats['Total Return [%]'], 'V': best_params['v'], 'VOL': best_params['vol']
            }
            melhores_resultados.append(res)
            print(f"✅ Campeão {asset}: V = {res['V']} | Vol > {res['VOL']}x | PF: {res['PF']:.3f} | Retorno: {res['Return']:.2f}%")
        else:
            print(f"❌ {asset}: Sem configuração lucrativa viável (>50 trades)")

        # Limpa o resto da memória antes da próxima moeda
        del v1, v5, v15, vol1, vol_avg, close
        gc.collect()

    except Exception as e:
        print(f"❌ Erro crítico em {asset}: {e}")

print("\n🏆 RANKING DEFINITIVO - ASSINATURA INDIVIDUAL DE CADA ATIVO:")
ranking = sorted(melhores_resultados, key=lambda x: x['PF'], reverse=True)
for i, r in enumerate(ranking, 1):
    print(f"{i}. {r['Ativo']}: [ V = {r['V']:<3.1f} | VOL = {r['VOL']:<3.1f} ] -> PF = {r['PF']:.3f}")

