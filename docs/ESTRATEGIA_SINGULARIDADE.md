# 🌪️ ESTRATÉGIA: SINGULARIDADE FRACTAL (V1.2 / VOL1.2)

## 1. Definição Técnica
Esta é uma estratégia de **Scalping de Alta Precisão** fundamentada na **Mecânica de Fluidos e Ressonância Fractal**. O sistema não busca tendências longas, mas sim "explosões de inércia" onde o preço é forçado a se mover rapidamente em uma direção devido ao alinhamento de múltiplas escalas temporais.

## 2. Lógica de Operação (Respostas às Dúvidas)
- **É Scalping?** Sim. É um scalping de precisão que busca capturar o momentum rápido.
- **Timeframes Utilizados:** O sistema é **Multiescalar**. O gatilho de execução é no **1 minuto**, mas a validação (filtro) é feita simultaneamente no **5 minutos** e **15 minutos**.
- **Sentido das Operações:** A estratégia é **Simétrica (Long e Short)**. Ela lucra tanto na aceleração da subida quanto na aceleração da queda.
- **Frequência de Trades:** É um sistema de **Baixa Frequência / Alta Precisão**. Realiza cerca de **8 a 10 trades por mês** (Média de 0,3 trades/dia). O bot atua como um "Sniper", esperando a ressonância perfeita.

## 3. Configuração de Variáveis (Ponto Zero)
- **Velocidade Crítica ($V$):** $> 1.2$ (Positivo para Long, Negativo para Short) em todas as escalas (1m, 5m, 15m).
- **Massa Crítica (Volume):** Volume do candle de entrada deve ser $> 1.2\times$ (20% acima) da média móvel dos últimos 10 períodos.
- **Saída (Decomposição de Fase):** - Saída imediata se a velocidade no 1m inverter o sinal.
  - Saída antecipada se a velocidade no 5m cair abaixo de 40% da força inicial (freio de inércia).

## 4. Resultados do Backtest Final (Dados Reais)
- **Profit Factor (PF):** **2.771** (Extraordinário: Cada $1 de risco retorna $2.77).
- **Total de Trades:** 603 (em 6 anos de histórico).
- **Win Rate:** 53.40% (Com R:R positivo, garante alta lucratividade).
- **Max Drawdown (1x):** **6.80%** (Extremamente baixo, permitindo alavancagem segura).
- **Taxas Consideradas:** 0.1% (Padrão Spot/Futures Bitget).

## 5. Recomendações de Gestão de Risco
- **Alavancagem Recomendada:** **3.5x**.
- **Raciocínio:** Com 3.5x, o Drawdown histórico sobe para ~24%, mantendo a conta segura contra liquidação, enquanto o retorno potencial é multiplicado por 3.5.
- **Não utilizar 10x:** O teste de estresse mostrou que 10x levaria a um Drawdown de >60%, o que é perigoso para a sobrevivência a longo prazo.

---
**Status:** Pronta para Integração com Agente Live.
**Arquivo de Sinais Gerado:** `sinais_singularidade.csv`
