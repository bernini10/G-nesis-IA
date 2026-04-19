# Guia de Contribuição — Projeto Gênesis

Obrigado por querer contribuir! Este projeto é uma pesquisa colaborativa sobre leis determinísticas em mercados financeiros usando física aplicada.

---

## Filosofia do Projeto

O Projeto Gênesis parte de uma premissa científica: **o mercado não é completamente aleatório**. Em janelas específicas de transição de fase, forças físicas mensuráveis criam probabilidades assimétrias que podem ser exploradas de forma sistemática.

Toda contribuição deve ser guiada por **prova, não por intuição**.

---

## Como Contribuir

### 1. Fork e Branch

```bash
git fork https://github.com/bernini10/G-nesis-IA.git
git checkout -b feat/sua-lei-fisica
```

### 2. Tipos de Contribuição Aceitos

**Novas Leis Físicas**
- Propor uma nova lei determinística com fundamentação teórica
- Implementar o backtest seguindo o padrão do projeto
- Validar nos mesmos 6 anos de dados (BTC 2020-2025)

**Refinamento de Leis Existentes**
- Adicionar filtros que melhorem o Profit Factor sem reduzir o número de trades abaixo de 1/dia
- Adaptar as leis para novos ativos ou timeframes

**Infraestrutura**
- Melhorias no downloader de dados
- Novos indicadores físicos no `core/physics.py`
- Melhorias no pipeline de agentes IA

**Documentação**
- Tradução para outros idiomas
- Exemplos de uso
- Tutoriais

---

## Critérios Mínimos para Novas Leis

Uma nova lei física proposta deve demonstrar:

| Critério | Mínimo |
|---|---|
| Win Rate | >= 55% |
| Profit Factor | >= 1.5 |
| Trades/dia | >= 0.5 |
| Anos positivos | >= 4/6 |
| Max Drawdown | <= 25% |
| Validação OOS | Obrigatória (últimos 2 anos) |

---

## Padrão de Código

### Estrutura de uma nova lei

```python
"""
LEI DO [NOME] — Fundamentação: [área da física]

Enunciado: "..."

Lógica:
  LONG  : [condição]
  SHORT : [condição]
  EXIT  : [condição]
"""

import pandas as pd
import numpy as np
import vectorbt as vbt

def calcular_sinais_[nome_lei](df_exec, df_ancora, **params):
    """
    Parâmetros
    ----------
    df_exec   : DataFrame de execução (OHLCV)
    df_ancora : DataFrame âncora (OHLCV)
    
    Retorna
    -------
    (entries_long, exits_long, entries_short, exits_short)
    """
    pass


if __name__ == '__main__':
    df_exec = pd.read_parquet('data/ohlcv/BTC_USDT_15m.parquet')['2020-01-01':'2025-12-31']
    df_anc  = pd.read_parquet('data/ohlcv/BTC_USDT_1h.parquet')['2020-01-01':'2025-12-31']
```

### Regras de código

- Sem comentários óbvios — o código deve ser auto-explicativo
- Usar pandas e numpy (sem bibliotecas extras desnecessárias)
- Backtest sempre com `fees=0.0006` e `init_cash=10_000`
- Frequência do backtest compatível com o timeframe de execução

---

## Pull Request

Seu PR deve incluir:

1. **Descrição clara** da lei física proposta
2. **Output completo** do backtest (copiar o terminal)
3. **Validação OOS** obrigatória (2024-2025 como dados de teste)
4. **Comparação** com as leis existentes

Template do PR:

```markdown
## Nova Lei: [Nome]

### Fundamentação Física
[Qual lei da física embasa esta estratégia]

### Enunciado
[Uma frase descrevendo o padrão]

### Lógica
LONG  : [condição]
SHORT : [condição]
EXIT  : [condição]

### Resultados (BTC 2020-2025)
- Trades: X (Y/dia)
- Win Rate: X%
- Profit Factor: X
- Sharpe: X
- Max DD: X%

### Validação OOS (2024-2025)
- WR: X%  | PF: X  | DD: X%
```

---

## Código de Conduta

- Seja respeitoso e construtivo
- Dados e evidências valem mais que opiniões
- Compartilhe descobertas negativas também — saber o que não funciona é tão valioso quanto o que funciona

---

*"A física não tem opinião. Ela simplesmente é."*
