# SDD: Laboratório Quântico de Scalping (VWAP, Volume-Time, Entropia)

## 1. Objetivo
Criar três scripts de backtest isolados para simular operações de scalping de alta frequência, aplicando novas leis da física de mercado, utilizando a base de dados de 5m ou 1m disponível e o motor `vectorbt`.

## 2. Regra de Ouro (Protocolo Ponto Zero)
- É ESTRITAMENTE PROIBIDO alterar o arquivo `core/physics.py` ou qualquer arquivo existente.
- Toda a matemática nova (cálculos de VWAP, compressão e simulação de volume) deve ser feita dentro dos novos scripts usando o Pandas, aplicando a lógica por cima do DataFrame gerado pelo `pipeline_fisica`.

## 3. Especificação dos 3 Scripts a serem criados na pasta raiz:

### Script 1: `experimento_scalp_gravidade_vwap.py`
- **Teoria:** Reversão à Média Gravitacional.
- **Lógica:** Calcular a VWAP diária. Quando o preço (`close`) e a aceleração se afastam excessivamente da VWAP (usar bandas de desvio padrão curtas, ex: 2.0), gerar sinal contrário (contra-tendência) esperando a volta ao núcleo (VWAP).
- **Saída:** Relatório do `vectorbt` no terminal.

### Script 2: `experimento_scalp_distorcao_volume.py`
- **Teoria:** O tempo é relativo ao volume.
- **Lógica:** Em vez de usar o tempo estático, criar uma métrica onde a "Velocidade Relativa" é multiplicada pela anomalia de Volume do candle (Volume atual / Média de Volume de 20 períodos). Abrir trade direcional apenas quando houver um pico massivo de volume junto com aceleração no mesmo sentido. Alvos curtos.
- **Saída:** Relatório do `vectorbt` no terminal.

### Script 3: `experimento_scalp_entropia.py`
- **Teoria:** Pressão Termodinâmica (Compressão e Explosão).
- **Lógica:** Criar um "Sensor de Entropia" medindo a distância entre as Bandas de Bollinger e o ATR curto (volatilidade). Quando a volatilidade atinge mínimas extremas (fase de baixa entropia/vácuo), armar o gatilho. Entrar a favor do primeiro vetor de velocidade que romper a compressão.
- **Saída:** Relatório do `vectorbt` no terminal.

## 4. Ordem de Execução
O agente deve gerar os três arquivos `.py` correspondentes contendo o `if __name__ == "__main__":` com o print dos resultados do VectorBT para cada um.
