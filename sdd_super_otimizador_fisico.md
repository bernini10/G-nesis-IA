# SDD: Otimização Exaustiva por Leis da Física Determinística

## 1. Objetivo
Criar o script `otimizador_fisico_puro.py` para encontrar as constantes universais (Velocidade, Aceleração, Massa e Viscosidade) que maximizam o lucro no Scalping, sem usar indicadores convencionais.

## 2. Parâmetros Determinísticos para Busca (Grid Search):
- **Vetor Velocidade (v):** Variar limiar de 0.1 a 1.5.
- **Vetor Aceleração (a):** Variar limiar de 0.01 a 0.8.
- **Coeficiente de Massa (m):** Relacionar Volume/Preço, variando de 0.5 a 4.0.
- **Fator de Elasticidade (k):** Distância da média física (VWAP), variando a constante de mola.
- **Timeframes (t):** Sincronização de (1m + 5m), (1m + 15m) e (5m + 30m).

## 3. Lógica de Validação:
- O script deve percorrer todas as combinações no VectorBT.
- Critério: Encontrar a "Singularidade" (O ponto onde o Profit Factor é > 2.0 com o maior número de trades possível).

## 4. Regra de Ouro (Protocolo Ponto Zero):
- Proibido o uso de: RSI, MACD, IFR, Nuvem de Ichimoku ou qualquer indicador de análise técnica clássica.
- Basear tudo em: from core.physics import pipeline_fisica.
- Se a coluna não existir no pipeline, calculá-la como derivada direta (diff) do preço ou volume.
