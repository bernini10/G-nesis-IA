# Projeto Gênesis — Motor de Física Determinística para Mercados

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![Status](https://img.shields.io/badge/Status-Pesquisa%20Ativa-brightgreen)]()
[![Backtested](https://img.shields.io/badge/Backtested-6%20anos%20BTC-orange)]()
[![Win Rate](https://img.shields.io/badge/Win%20Rate-64.2%25-success)]()
[![Sharpe](https://img.shields.io/badge/Sharpe%20Ratio-9.10-success)]()

> **"No mercado, como na física, toda ação tem uma reação previsível quando você conhece as forças em jogo."**

---

## O que é este projeto?

O **Projeto Gênesis** é um motor de pesquisa de trading algorítmico que aplica **leis da física clássica e moderna** ao mercado de criptomoedas para encontrar padrões determinísticos.

A premissa central: o mercado não é aleatório em janelas de transição de fase. Quando forças físicas mensuráveis (velocidade, aceleração, pressão, temperatura, inércia) se alinham, a probabilidade de movimento numa direção específica aumenta significativamente.

Este repositório contém:
- O **motor de busca exaustiva** que testou 376 estratégias físicas
- As **leis determinísticas descobertas** e validadas em 6 anos de dados
- O **pipeline de agentes IA** para geração automática de estratégias
- Ferramentas de download, backtest e operação ao vivo

---

## Lei Principal Descoberta: Divergência de Fases

Após testar 376 estratégias baseadas em 8 áreas da física (Newton, Termodinâmica, Ondas, Fluidos, Gravitação, Eletromagnetismo), uma lei emergiu com clareza matemática:

### Enunciado

> *"Quando a onda macro (1h) preserva seu vetor de momento e a micro-onda (15m) exibe divergência de fase temporária, o sistema entra em estado de máxima probabilidade de restauração. A força restauradora retorna o preço à trajetória macro."*

### Lógica

```
LONG  : vel_1h > 0  AND  vel_15m < 0  AND  close > MA50(1h)
SHORT : vel_1h < 0  AND  vel_15m > 0  AND  close < MA50(1h)
EXIT  : aceleração_15m inverte sinal
```

Em linguagem simples: **compra a retração dentro de um uptrend; vende o rally dentro de um downtrend**. A saída acontece quando a aceleração se esgota — o sinal físico de que a força restauradora terminou.

### Resultados Validados (BTC/USDT, 2020–2025)

| Métrica | Resultado |
|---|---|
| Trades totais | **4.861** (2,22/dia) |
| Win Rate | **64,25%** |
| Profit Factor | **3,064** |
| Sharpe Ratio | **9,101** |
| Calmar Ratio | **70,56** |
| Sortino Ratio | **17,185** |
| Max Drawdown | **6,17%** |
| Retorno 6 anos | **2.355.558%** |
| Anos positivos | **6/6** |

### Consistência Ano a Ano

| Ano | Trades | Win Rate | Profit Factor | Retorno | Max DD |
|---|---|---|---|---|---|
| 2020 | 841 | 62,3% | 2,657 | +360% | 5,1% |
| 2021 | 776 | 70,7% | 4,293 | +2502% | 3,9% |
| 2022 (bear) | 821 | 65,7% | 2,896 | +491% | 6,2% |
| 2023 (lateral) | 799 | 59,2% | 2,783 | +160% | 2,8% |
| 2024 | 780 | 66,0% | 3,739 | +291% | 2,7% |
| 2025 | 827 | 62,3% | 2,914 | +217% | 2,9% |

### Robustez

- **Walk-forward validation**: 4/4 anos out-of-sample positivos
- **Degradação OOS**: apenas -0,15pp de Win Rate (estatisticamente nula)
- **Multi-ativo**: 9/9 ativos testados com WR ≥ 50% (ETH, SOL, BNB, ADA, LTC, XRP, BCH, LINK, DOGE)
- **Multi-regime**: rentável em todos os regimes incluindo COVID Crash (+65%), Luna Crash (+173%), FTX Crash (+11%)

---

## Lei Secundária: Titã V6 (Rompimento de Sigma)

A primeira lei do projeto, baseada no rompimento de bandas de volatilidade:

```
LONG  : close > MA20 + 0.5σ  AND  vel_30m > 0  AND  acc_5m > 0
SHORT : close < MA20 - 0.5σ  AND  vel_30m < 0  AND  acc_5m < 0
EXIT  : close cruza MA20
```

| Métrica | BTC | ETH |
|---|---|---|
| Win Rate | 62,58% | 56,41% |
| Profit Factor | 2,88 | 2,83 |
| Sharpe | 2,97 | 6,73 |
| Trades/ano | ~154 | ~429 |

---

## Estrutura do Repositório

```
genesis-ia/
│
├── core/                          # Motor de física
│   └── physics.py                 # Pipeline base: velocidade, aceleração
│
├── leis/                          # Leis determinísticas descobertas
│   ├── lei_divergencia_fases_v1.py  # Lei Principal (HF, 2.2 trades/dia)
│   └── tita_v6_core.py            # Lei Titã V6 (função pura)
│
├── backtests/                     # Motor de busca e análise
│   ├── buscador_fisica_hf.py      # Busca exaustiva (376 estratégias)
│   ├── analise_profunda_divergencia.py
│   ├── otimizador_divergencia_hf.py
│   └── validacao_cruzada_divergencia.py
│
├── experimentos/                  # Laboratório de pesquisa
│   └── experimento_*.py           # 15 experimentos físicos exploratórios
│
├── agents/                        # Pipeline de agentes IA
│   ├── graph.py                   # Orquestrador LangGraph
│   ├── sdd_spec.py                # Agente: tese → especificação
│   ├── vibe_coder.py              # Agente: spec → código Python
│   └── validator.py               # Agente: executa testes pytest
│
├── live/                          # Trading ao vivo
│   └── monitor_live.py            # Monitor CCXT (Bitget/Bybit)
│
├── data/                          # Gerenciamento de dados
│   ├── downloader_universal.py    # Download OHLCV (qualquer exchange)
│   └── minerador_tradfi.py        # Dados TradFi (Yahoo Finance)
│
├── resultados/                    # Resultados validados
│   ├── relatorio_divergencia_v1.txt
│   ├── relatorio_tita_v6.txt
│   ├── trades_divergencia_v1.csv  # 4.861 trades documentados
│   └── candidatas_hf_aprovadas.csv
│
├── docs/                          # Documentação técnica
│   ├── FISICA_APLICADA.md
│   ├── TEORIA_E_LEI.md
│   └── GUIA_LIVE_TRADING.md
│
├── main.py                        # Webhook FastAPI (alertas TradingView)
├── requirements.txt
├── .env.example
└── setup.sh
```

---

## Instalação Rápida

```bash
# 1. Clonar o repositório
git clone https://github.com/bernini10/G-nesis-IA.git
cd G-nesis-IA

# 2. Criar ambiente virtual
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# 3. Instalar dependências
pip install -r requirements.txt

# 4. Configurar credenciais (opcional, só para live trading)
cp .env.example .env
# edite .env com suas chaves da exchange

# 5. Baixar dados históricos (necessário para backtests)
python data/downloader_universal.py --symbol BTC/USDT --interval 15m
python data/downloader_universal.py --symbol BTC/USDT --interval 1h
```

---

## Como Usar

### Executar o Backtest da Lei Principal

```bash
python leis/lei_divergencia_fases_v1.py
```

Saída esperada:
```
Trades totais   : 4,861  (2.22/dia)
Win Rate        : 64.25%
Profit Factor   : 3.064
Sharpe Ratio    : 9.101
Max Drawdown    : 6.17%
```

### Rodar a Busca Exaustiva (376 estratégias)

```bash
python backtests/buscador_fisica_hf.py
```

> Aviso: execução demora ~15 minutos dependendo do hardware.

### Validação Cruzada Completa

```bash
python backtests/validacao_cruzada_divergencia.py
```

### Pipeline de Agentes IA (gerar nova estratégia automaticamente)

```python
from agents.graph import build_graph

app = build_graph()
result = app.invoke({
    "thesis": "Comprar quando o volume dobra e a velocidade é positiva no 5m",
    "spec": None, "code": None, "test_result": None, "status": "start"
})
print(result["test_result"])
```

### Live Trading (requer .env configurado)

```bash
python live/monitor_live.py
```

---

## Arquitetura do Motor de Física

```
Preço Bruto (OHLCV)
        ↓
[core/physics.py]
        ↓
Velocidade v = ΔP/Δt        (variação percentual)
Aceleração a = Δv/Δt        (derivada segunda)
Jerk       j = Δa/Δt        (derivada terceira)
        ↓
[Filtros Físicos Opcionais]
        ↓
Temperatura    = σ(v, 20p)   (volatilidade realizada)
Pressão        = Volume / Banda  (compressão)
Número Reynolds = |v| / viscosidade  (turbulência)
Torque         = dist_VWAP × aceleração
Energia Cinética = 0.5 × vol_z × v²
        ↓
[Lei Determinística]
        ↓
Sinal LONG / SHORT / NEUTRO
        ↓
[VectorBT] Backtest | [CCXT] Live Trading
```

---

## Leis Físicas Testadas

| Lei | Área | Resultado |
|---|---|---|
| Inércia (Newton 1) | Mecânica Clássica | WR ~16%, descartada |
| F=ma com Volume (Newton 2) | Mecânica Clássica | WR ~19%, descartada |
| Ação-Reação (Newton 3) | Mecânica Clássica | WR ~25%, descartada |
| Temperatura do Mercado | Termodinâmica | Filtro útil |
| Entropia de Shannon | Termodinâmica | Filtro marginal |
| Pressão de Vapor (Volume/Banda) | Termodinâmica | WR ~30%, descartada |
| Ressonância (Cruzamento de MAs) | Ondas | WR variável |
| Efeito Doppler (frequência VWAP) | Ondas | Filtro útil |
| Interferência Construtiva | Ondas | WR ~55% |
| Número de Reynolds | Fluidos | Filtro útil |
| Viscosidade de Mercado | Fluidos | Filtro marginal |
| Fluxo Laminar/Turbulento | Fluidos | Filtro útil |
| VWAP como Centro de Massa | Gravitação | WR ~25%, descartada |
| Potencial Gravitacional (Z-score) | Gravitação | WR ~30%, descartada |
| RSI como Campo EM | Eletromagnetismo | WR ~62% (mas PF < 1) |
| MACD como Indução | Eletromagnetismo | WR ~25%, descartada |
| **Divergência de Fases (MTF)** | **Multi-Timeframe** | **WR 64.2%, PF 3.06 ✅** |

---

## Contribuindo

Este projeto é aberto à comunidade. Veja [CONTRIBUTING.md](CONTRIBUTING.md) para as regras.

**Regra de ouro**: toda proposta de nova lei ou modificação deve incluir:
1. Fundamentação física/matemática
2. Backtest com os mesmos 6 anos de dados
3. Win Rate ≥ 55% e Profit Factor ≥ 1.5
4. Validação out-of-sample (últimos 2 anos)

---

## Aviso de Risco

**IMPORTANTE**: Este projeto é para fins educacionais e de pesquisa. Resultados históricos de backtest **não garantem** resultados futuros. Negociação de criptomoedas envolve risco substancial de perda. Os autores **não se responsabilizam** por perdas financeiras.

---

## Citação

Se usar este trabalho em pesquisa, cite:

```
@software{genesis_ia_2026,
  author = {bernini10 and Genesis IA},
  title  = {Projeto Gênesis: Motor de Física Determinística para Mercados},
  year   = {2026},
  url    = {https://github.com/bernini10/G-nesis-IA}
}
```

---

*Projeto Gênesis — Onde a física encontra o mercado.*
