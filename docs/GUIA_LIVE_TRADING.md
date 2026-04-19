# Guia de Live Trading — Lei da Divergência de Fases

> **AVISO**: Leia os riscos completos antes de operar com capital real. Este guia é para fins educacionais.

---

## Pré-requisitos

- Conta em Bitget ou Bybit com futuros USDT habilitados
- API Key com permissões: Leitura + Trading (sem saque)
- Python 3.10+ com dependências instaladas
- `.env` configurado com suas credenciais

---

## Configuração Inicial

### 1. Criar API Key na Exchange

**Bitget:**
1. Conta → API Management → Create API
2. Permissões: Contract Read + Contract Write
3. IP Whitelist: adicionar seu IP (recomendado)

**Bybit:**
1. Account & Security → API Management → Create New Key
2. Unified Trading: Read + Write
3. Ativar apenas futuros USDT

### 2. Configurar .env

```bash
cp .env.example .env
nano .env  # ou qualquer editor
```

Preencha:
```
BITGET_API_KEY=...
BITGET_SECRET=...
BITGET_PASSPHRASE=...
USE_TESTNET=true  # sempre testar primeiro!
```

### 3. Testar na Testnet

```bash
python live/monitor_live.py
```

Observe por pelo menos 24h na testnet antes de mudar `USE_TESTNET=false`.

---

## Parâmetros Recomendados

### Conservador (iniciante)
```
Alavancagem: 1x
Alocação por trade: 10-20% do capital
Stop loss: não usar (a lei já tem saída por aceleração)
```

### Moderado (após 30 dias validado)
```
Alavancagem: 2-3x
Alocação por trade: 30-40% do capital
```

### Avançado (operador experiente)
```
Alavancagem: 5-10x
Alocação por trade: 40% do capital
Reinvestimento: ativo (efeito composto)
```

**Nunca use alavancagem >10x** — o backtest com 10x mostrou drawdowns de ~80%.

---

## Como Funciona o Monitor

O `monitor_live.py` executa em loop contínuo:

1. A cada 15 minutos: busca velas 15m e 1h via CCXT
2. Calcula os sinais da Lei da Divergência de Fases
3. Se sinal LONG/SHORT → coloca ordem market
4. Se sinal de saída → fecha posição existente
5. Exibe dashboard com Rich (posições, PnL, sinais)

```
┌─────────────────────────────────────────┐
│  Gênesis IA — Live Monitor              │
│  BTC/USDT:USDT | 1h/15m | MA50         │
├─────────────────────────────────────────┤
│  Sinal 1h : LONG  (+0.0021)             │
│  Vel  15m : -0.0008 (DIVERGENCIA ✅)    │
│  Close > MA50: YES                      │
│  ACAO: ABRIR LONG                       │
├─────────────────────────────────────────┤
│  Posição  : LONG  0.001 BTC             │
│  PnL      : +$12.40 (+0.12%)           │
│  Próx. atualização: 14:30:00            │
└─────────────────────────────────────────┘
```

---

## Gestão de Risco

### Regras Inegociáveis

1. **Nunca arriscar mais de 5% do portfólio total** em uma única estratégia
2. **Monitorar drawdown diário**: se > 3%, parar por 24h
3. **Backup manual**: manter histórico de todas as ordens
4. **Segurança da API**: nunca habilitar permissão de saque

### Sinais de Alerta

Pare a estratégia imediatamente se:
- Drawdown da semana > 10%
- Win Rate das últimas 20 operações < 45%
- Profit Factor das últimas 50 operações < 1.0
- Exchange com problemas de liquidez

---

## Monitoramento

### Logs

O monitor grava logs em `logs/genesis_live.log`. Verifique regularmente:

```bash
tail -f logs/genesis_live.log
```

### Métricas a acompanhar semanalmente

- Win Rate (meta: > 55%)
- Profit Factor (meta: > 1.5)
- Max Drawdown semanal (limite: 5%)
- Número de trades (esperado: ~15/semana)

---

## Troubleshooting

**"Insufficient margin"**: reduzir alavancagem ou alocação
**"Order not found"**: a exchange pode ter fechado a posição por liquidação — verificar imediatamente
**"Rate limit exceeded"**: o monitor está fazendo requisições demais — verificar intervalo de atualização
**API Key inválida**: regenerar na exchange e atualizar `.env`

---

## Aviso Final

Resultados históricos de backtest representam condições ideais. Em operação real:
- Slippage pode aumentar custos em ~0.01-0.05%
- Execução pode atrasar alguns segundos
- Gaps de preço podem ocorrer em momentos de alta volatilidade

Comece SEMPRE com capital que você pode perder completamente. Opere por pelo menos 3 meses em modo conservador antes de aumentar alavancagem.
