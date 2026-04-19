# 🤖 PROTOCOLO DE EXECUÇÃO: ESTRATÉGIA TITÃ V6
**Atenção Agente Operacional:** Este documento contém a especificação técnica validada em backtest para operar o motor "Titã V6" no mercado de Futuros da Bybit. Siga os parâmetros de risco de forma estrita.

## 1. ESPECIFICAÇÕES DO ATIVO E TEMPO
* **Exchange:** Bybit (Derivativos/USDT Perpetual)
* **Ativo:** BTCUSDT
* **Gráfico Âncora (Macro):** 30 Minutos (Para Média de 20, Desvio Padrão e Velocidade)
* **Gráfico de Ação (Micro):** 5 Minutos (Para Aceleração, Gatilho de Preço e Saída)

## 2. OS PARÂMETROS OTIMIZADOS (NÃO ALTERAR)
* **Sigma (Multiplicador do Desvio Padrão):** 0.3
* **Sensibilidade (Gatilho de Velocidade):** 0.7

## 3. LÓGICA DE OPERAÇÃO
A estratégia baseia-se em Fuga de Volatilidade aliada a Inércia Direcional.
* **ENTRADA LONG:** Preço de 5m fecha > (Média20_30m + (DesvioPadrao20_30m * 0.3)) **E** Velocidade_30m > 0.7 **E** Aceleração_5m > 0.
* **ENTRADA SHORT:** Preço de 5m fecha < (Média20_30m - (DesvioPadrao20_30m * 0.3)) **E** Velocidade_30m < -0.7 **E** Aceleração_5m < 0.
* **SAÍDA (Ambas):** Ocorre unicamente quando o preço de fechamento de 5m cruza a Média Simples de 20 períodos do gráfico de 30m (Reversão à Média).

## 4. GERENCIAMENTO DE RISCO E CAPITAL (POSITION SIZING)
* **Alavancagem:** 10x (Isolada ou Cross, desde que o Position Sizing seja respeitado).
* **Alocação Base:** 40% do Capital Disponível da conta alocado como Margem Inicial da ordem.
* **Efeito Composto (Bola de Neve):** A cada trade fechado, recalcular os 40% sobre o novo Saldo Líquido.
* **Trava de Teto (Hard Cap):** [A DEFNIR PELO USUÁRIO NO CÓDIGO DA API]. O agente deve limitar o tamanho nocional máximo da ordem para evitar *Slippage* institucional. Lucros excedentes não devem ser reinvestidos nesta estratégia.
* **Conflitos de Direção:** Se um sinal de compra e venda ocorrerem simultaneamente, a ordem prioritária é o FECHAMENTO da posição atual.

## 5. RESULTADOS HISTÓRICOS ESPERADOS (BENCHMARK)
* **Win Rate:** ~69.5%
* **Profit Factor:** 4.17
* **Max Drawdown de Capital Alavancado:** ~42.19% (O agente de execução deve estar ciente de que quedas agudas são esperadas e fazem parte do modelo estatístico para capturar tendências longas).
