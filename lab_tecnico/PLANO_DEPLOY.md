# PLANO DE AÇÃO — CRUZAMENTO MÁGICO AO VIVO

## STATUS ATUAL
- Estratégia validada em backtest 2020–2026 (30m)
- Ativos testados: BTC, ETH, XRP, ADA, LINK, LTC, BNB, SOL, DOT, DOGE, BCH
- Ativos aprovados (WR≥50%, PF≥1.1): ETH, XRP, ADA, LINK, LTC, DOT, BCH, BTC

---

## FASE 1 — EXPANDIR ATIVOS (FAZER ANTES DE TUDO)

### Objetivo
Quanto mais ativos operando simultaneamente → mais trades → mais consistência → menor dependência de um único par.

### Ativos a testar (próximos backtests)
Baixar dados 30m da Binance e rodar o cruzamento_magico.py:

**Tier A — Alta liquidez Binance (prioridade máxima)**
- AVAX/USDT
- ATOM/USDT
- NEAR/USDT
- OP/USDT
- ARB/USDT
- MATIC/USDT
- FIL/USDT
- UNI/USDT
- AAVE/USDT
- INJ/USDT

**Tier B — Média liquidez**
- TRX/USDT
- ETC/USDT
- APT/USDT
- SUI/USDT
- SEI/USDT
- WLD/USDT
- JTO/USDT
- PYTH/USDT
- TIA/USDT
- STRK/USDT

### Critério de aprovação
- WR ≥ 50%
- PF ≥ 1.10
- Sharpe ≥ 1.0
- DD Máx ≤ 80%
- Mínimo 200 trades no período

---

## FASE 2 — DEFINIR LISTA FINAL DE ATIVOS

Após os backtests, montar lista final com os aprovados das duas fases.
Meta: **15 a 25 ativos operando simultaneamente**.

---

## FASE 3 — CONSTRUIR O BOT AO VIVO

### Arquitetura decidida
```
TradingView (Pine Script + CRYPTOCAP:BTC.D)
        ↓  Alert → Webhook (JSON)
Servidor Python Flask  (VPS ou local)
        ↓
Binance API  →  Executa ordens
```

### Componentes a construir
1. **Pine Script** — adaptar código com `alertcondition()` para Long/Short/Exit
2. **Servidor Flask** — endpoint `/webhook` que recebe e valida o sinal
3. **Executor Binance** — módulo com `python-binance` para abrir/fechar posições
4. **Gerenciador de risco** — tamanho de posição, limite por ativo, stop global

### Parâmetros de operação (a definir)
- [ ] Capital total alocado
- [ ] % por trade (ex: 5% do capital por ativo)
- [ ] Usar alavancagem? Se sim, quanto? (1x, 2x, 3x?)
- [ ] Stop loss fixo ou só sinal de saída da estratégia?
- [ ] Operar long+short ou apenas long?

---

## FASE 4 — PAPER TRADING (SIMULAÇÃO AO VIVO)

Antes de capital real:
- Rodar 2–4 semanas em conta simulada (Binance Testnet)
- Validar que sinais do Pine Script batem com o backtest
- Monitorar latência webhook → execução

---

## FASE 5 — PRODUÇÃO

- Deploy VPS (ex: DigitalOcean $6/mês, sempre online)
- Capital real com posições pequenas no início
- Aumentar gradualmente conforme performance confirmada

---

## PERGUNTAS ABERTAS (DEFINIR COM O USUÁRIO)
1. Qual capital inicial para operar ao vivo?
2. Usar alavancagem? (impacta muito o DD Máx)
3. Operar short também ou só long?
4. Binance Futures ou Spot?
