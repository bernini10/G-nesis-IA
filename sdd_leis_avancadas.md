# SDD: Varredura de Leis de Pressão e Frequência

## 1. Objetivo
Aumentar a frequência de trades para > 1000/ano, mantendo Profit Factor > 1.1, aplicando novas leis físicas.

## 2. Novas Variáveis a Testar:
- **Pressão de Vapor (P):** (Volume / Bandwidth das Bandas Físicas). Testar limiares de explosão.
- **Frequência Doppler (f):** Número de oscilações acima/abaixo da VWAP nos últimos 20 períodos.
- **Torque (τ):** (Distância da VWAP * Aceleração).

## 3. Espaço de Varredura:
- Combinar as leis de Pressão com a Velocidade já existente.
- Testar saídas por "Exaustão" (quando a Pressão cai 50% do pico) em vez de apenas virada de Velocidade.

## 4. Filtros Hierárquicos:
- Reduzir a exigência do 1h para 0.2 (apenas direção) e focar na Pressão do 5m para liberar mais entradas.
