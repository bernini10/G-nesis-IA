"""
MOTOR LÓGICO: TITÃ V6 (Rompimento de Volatilidade e Momento)
ATIVO ALVO: BTC/USDT (Derivativos / Futuros)
"""
import pandas as pd

def calcular_sinais_tita(df_30m: pd.DataFrame, df_5m: pd.DataFrame, sig: float = 0.3, sen: float = 0.7):
    # 1. Sincronização do Tempo Macro (Âncora)
    df_30m_sync = df_30m.reindex(df_5m.index, method='ffill')
    
    # 2. Física do Preço
    df_5m['acceleration'] = df_5m['velocity'].diff()
    std_30m = df_30m_sync['close'].rolling(20).std()
    mean_30m = df_30m_sync['close'].rolling(20).mean()
    
    # 3. GATILHOS DE ENTRADA
    # LONG: Preço rompe o Muro Superior + Velocidade alta + Aceleração positiva
    t_l_ent = (df_5m['close'] > mean_30m + (std_30m * sig)) & (df_30m_sync['velocity'] > sen) & (df_5m['acceleration'] > 0)
    # SHORT: Preço rompe o Muro Inferior + Velocidade negativa alta + Aceleração negativa
    t_s_ent = (df_5m['close'] < mean_30m - (std_30m * sig)) & (df_30m_sync['velocity'] < -sen) & (df_5m['acceleration'] < 0)

    # 4. GATILHOS DE SAÍDA (Stop / Take Profit Móvel na Média)
    # Fecha LONG se o preço cruzar a Média de 20 para baixo
    t_l_ext = df_5m['close'] < mean_30m
    # Fecha SHORT se o preço cruzar a Média de 20 para cima
    t_s_ext = df_5m['close'] > mean_30m

    # 5. Limpeza de Conflitos
    t_l_ent = t_l_ent & ~t_l_ext
    t_s_ent = t_s_ent & ~t_s_ext

    return t_l_ent, t_l_ext, t_s_ent, t_s_ext
