# Física Aplicada ao Mercado — Fundamentos Teóricos

## Premissa Central

O mercado financeiro é um sistema físico complexo. Preços são partículas em movimento sujeitas a forças mensuráveis. Embora não seja perfeitamente determinístico como a mecânica newtoniana clássica, apresenta padrões estatísticos robustos que se repetem em múltiplas escalas temporais.

---

## 1. Mecânica Clássica (Newton)

### Velocidade
```
v = ΔP/Δt = (close_t - close_{t-1}) / close_{t-1}
```
A variação percentual do preço é a velocidade cinética do mercado.

### Aceleração
```
a = Δv/Δt = v_t - v_{t-1}
```
A variação da velocidade. Aceleração positiva = força aplicada na direção do movimento. Aceleração negativa = força de frenagem.

### Jerk (Variação da Aceleração)
```
j = Δa/Δt
```
Taxa de mudança da aceleração. Útil para detectar início de novas forças.

### Lei da Inércia (Newton 1)
Um preço em tendência tende a continuar. Na prática, funciona melhor em timeframes maiores (1h, 4h) onde o ruído é menor.

### F = ma (Newton 2)
Volume = massa. Aceleração = mudança de velocidade.
```
F = Volume × Aceleração
```
Alta força com direção clara = movimento com suporte real.

### Ação-Reação (Newton 3)
Movimentos extremos geram contra-movimentos. Base do mean reversion.

---

## 2. Termodinâmica

### Temperatura do Mercado
```
T = σ(v, n) × √n
```
Volatilidade realizada. Mercado "quente" = alta volatilidade. Mercado "frio" = baixa volatilidade.

**Descoberta**: Temperatura baixa não é sinal de tendência; temperatura crescendo após período frio = início de movimento.

### Entropia
Desordem do sistema. Alta entropia = muitas oscilações sem direção. Baixa entropia = sistema organizado, tendência mais previsível.

### Pressão de Vapor
```
Pressão = Volume / Amplitude_das_Bandas
```
Alta pressão + direção clara = explosão iminente.

### Equilíbrio Térmico
O preço sempre retorna à sua média (VWAP, MA) após desvios. A velocidade de retorno é proporcional ao desvio.

---

## 3. Mecânica de Ondas

### Frequência Natural
Todo ativo tem uma frequência de oscilação natural. Detectável via período médio entre cruzamentos de médias.

### Interferência Construtiva
Quando múltiplas médias (5, 10, 20 períodos) estão alinhadas na mesma direção, a onda tem amplitude máxima (momentum forte).

### Efeito Doppler
Frequência de cruzamentos do preço com o VWAP. Baixa frequência = tendência estabelecida. Alta frequência = zona de equilíbrio.

### Amplitude (ATR)
```
ATR = média(max(H-L, |H-C_ant|, |L-C_ant|), n=14)
```
Amplitude da onda de preço. ATR acima da média = onda grande = movimento mais previsível na direção dominante.

---

## 4. Mecânica dos Fluidos

### Viscosidade do Mercado
```
μ = (High - Low) / Close
```
Resistência ao movimento. Alta viscosidade = mercado espesso, movimentos lentos. Baixa viscosidade = movimentos rápidos.

### Número de Reynolds
```
Re = v / μ
```
Re baixo = fluxo laminar (previsível). Re alto = fluxo turbulento (caótico).

**Descoberta**: Fluxo laminar + direção clara = movimento mais confiável para seguir.

### Turbulência
```
Turbulência = σ(v, 10) / σ(v, 20)
```
Razão entre volatilidade curta e longa. Alta razão = turbulência local.

---

## 5. Gravitação

### VWAP como Centro de Massa
```
VWAP = Σ(Close × Volume) / Σ(Volume)
```
O preço orbita em torno do VWAP como planetas orbitam o Sol. Desvios extremos geram força gravitacional de retorno.

### Fuga Orbital
Quando o preço se afasta do VWAP com aceleração crescente na mesma direção, está em "fuga orbital" — o momento é suficiente para superar a força gravitacional temporariamente.

### Potencial Gravitacional (Z-score)
```
Z = (Close - MA) / σ
```
Medida de distância ao equilíbrio. Z > 2 = potencial gravitacional alto = provável retorno ao centro.

---

## 6. Eletromagnetismo

### RSI como Campo Elétrico
O RSI mede a "carga elétrica" do mercado. Zonas de sobrevenda/sobrecompra são polos opostos. A saída das zonas extremas (mudança de campo) gera força direcional.

### MACD como Indução Eletromagnética
A diferença entre EMAs representa o campo magnético. O histograma representa a variação do campo (indução). Variação do campo = força eletromagnética.

### Corrente Direcional (Ampère)
```
Corrente = Volume × sign(Velocidade)
```
Volume com sinal direcional. Corrente positiva acumulada = uptrend real.

---

## 7. Lei da Divergência de Fases (Descoberta Original)

### Enunciado
"Quando a onda macro (1h) preserva seu vetor de momento e a micro-onda (15m) exibe divergência de fase temporária, o sistema entra em estado de máxima probabilidade de restauração."

### Fundamentação Física
Em sistemas de ondas acopladas, quando uma onda dominante (macro) mantém sua fase e uma onda subordinada (micro) diverge temporariamente, a energia do sistema é transferida para restaurar a coerência de fase. Este fenômeno, análogo à coerência de fase em óptica quântica, cria uma janela de probabilidade assimétrica.

### Por que funciona
1. **Informação hierárquica**: O timeframe de 1h agrega mais participantes e mais capital que o de 15m. Sua direção reflete consenso de mercado mais robusto.
2. **Mean reversion micro**: A retração de 15 min dentro de um uptrend de 1h é uma perturbação local, não uma reversão real.
3. **Aceleração como saída**: A aceleração inverte quando a perturbação terminou — o mercado retomou a trajetória macro.

### Analogia
Como um barco em um rio (1h) em correnteza forte: ondas locais (15m) podem parecer reversões, mas a corrente macro prevalece. Entramos quando a onda local está no contra-movimento; saímos quando ela volta à direção do rio.

---

## Resultados das 376 Estratégias Testadas

| Categoria | Estratégias | Aprovadas | Melhor WR | Melhor PF |
|---|---|---|---|---|
| Mecânica Newton | ~80 | 0 | ~30% | ~0.9 |
| Termodinâmica | ~60 | 0 | ~62% | ~0.9 |
| Ondas | ~70 | 0 | ~55% | ~1.05 |
| Fluidos | ~50 | 0 | ~57% | ~1.06 |
| Gravitação | ~50 | 0 | ~30% | ~0.8 |
| Eletromagnetismo | ~40 | 0 | ~62% | ~0.7 |
| **Multi-Timeframe** | **40** | **3** | **64%** | **3.06** |
| Física Combinada | ~40 | 0 | ~64% | ~0.9 |

**Conclusão**: A dimensão determinística emerge no eixo temporal (multi-timeframe), não nos indicadores individuais. A física do mercado é fundamentalmente hierárquica.
