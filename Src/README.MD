# 🤖 QRλBEL — Sistema Institucional de Trading Algorítmico

QRλBEL é um sistema proprietário de trading algorítmico desenvolvido para execução profissional no MetaTrader 5, com foco em:

- Execução institucional  
- Gestão de risco quantitativa  
- Automação completa de operações  
- Monitoramento em tempo real  
- Auditoria por logs e relatórios  
- Painel gráfico avançado (Dashboard)

O nome **QRλBEL** une o conceito **Quântico (QR)** com identidade própria, representando um sistema de tomada de decisão avançado, estatisticamente validado e adaptativo.

---

## ✅ Estrutura do Projeto


Robo_ForexMT5/
│
├── main.py → Executor principal do robô
├── telegram_bot.py → Sistema de alertas e monitoramento
├── config.json → Configuração geral do sistema
│
├── Estrategia/
│ └── estrategia_institucional.py
│
├── Logs/
│ └── XAUUSD/
│ ├── signals_raw.csv → Sinais gerados
│ ├── entries.csv → Entradas executadas
│ └── closed_trades.csv → Trades finalizados
│
├── dashboard.py → Dashboard institucional (Streamlit)
└── README.md


---

## ✅ Principais Funcionalidades

- ✅ Conexão automática com MetaTrader 5  
- ✅ Geração de sinais institucionais  
- ✅ Envio automático de ordens pendentes (STOP)  
- ✅ Gestão de risco percentual por operação  
- ✅ Cálculo automático de lote por risco  
- ✅ Controle de:
  - Máximo de trades por dia
  - Drawdown diário
  - Limite de exposição
- ✅ Controle de fechamento automático  
- ✅ Sistema completo de alertas via Telegram:
  - Inicialização
  - Status do robô
  - Heartbeat
  - Geração de sinais
  - Abertura de trade
  - Fechamento de trade
  - Resumo diário automático
- ✅ Dashboard institucional em tempo real  
- ✅ Logs completos para auditoria  
- ✅ Estatísticas avançadas:
  - Winrate
  - Expectancy
  - Profit Factor
  - Drawdown Máximo
  - Curva de Capital
  - Distribuição de Retornos

---

## ✅ Arquivo de Configuração (`config.json`)

Exemplo:

```json
{
  "MT5": {
    "PATH": "C:\\Program Files\\Terminal\\terminal64.exe",
    "LOGIN": 123456,
    "SERVER": "Broker-Server"
  },

  "ROBO": {
    "ativo": "XAUUSD",
    "timeframe": 30,
    "MODE": "live",
    "MAGIC_NUMBER": 234567,
    "RISK_PCT": 0.015,
    "LOT_MIN": 0.01,
    "LOT_MAX": 0.20,
    "MAX_TRADES_DIA": 3,
    "DRAWDOWN_MAXIMO": 0.20,
    "HEARTBEAT_MINUTOS": 30,
    "HORARIO_RESUMO": "20:00"
  },

  "ESTRATEGIA": {
    "RR_TARGET": 1.8,
    "TRAIL_MULT": 2.4,
    "LOOKBACK_BOS": 10,
    "LOOKBACK_FVG": 5,
    "LOOKBACK_SWING": 8,
    "ATR_Z_THRESHOLD": -0.10,
    "DISPLACEMENT_THR": 0.65
  },

  "TELEGRAM": {
    "TOKEN": "SEU_TOKEN",
    "CHAT_ID": "SEU_CHAT_ID"
  }
}

✅ Execução do Robô

python main.py

Ao iniciar, o sistema:

Conecta automaticamente ao MetaTrader 5

Inicia monitoramento via Telegram

Carrega dados do ativo

Ativa execução institucional em tempo real

✅ Execução do Dashboard

O dashboard utiliza automaticamente os dados da pasta:

Logs/XAUUSD/

Exibindo:

KPIs em tempo real

Curva de capital

Histórico de sinais

Trades fechados

Distribuição dos retornos

✅ Segurança e Controle de Risco

O QRλBEL utiliza múltiplas camadas de proteção:

✅ Limite diário de trades

✅ Controle de drawdown diário

✅ Gestão de risco percentual por trade

✅ Lote dinâmico automático

✅ Monitoramento contínuo via Telegram

✅ Logs de auditoria permanentes

✅ Tecnologias Utilizadas

Python

MetaTrader 5

Pandas

Streamlit

Plotly

Telegram Bot API

✅ Status do Projeto

🔒 Repositório privado

✅ Sistema funcional em produção

✅ Projeto proprietário

✅ Em constante evolução

✅ Preparado para integração futura com Machine Learning

⚠️ Aviso Legal

Este projeto é de uso exclusivamente educacional e experimental.
Não há qualquer promessa de lucro ou garantia de performance.
Todo o risco financeiro é de total responsabilidade do operador.

👤 Autor

Desenvolvido por:

Leonardo Rabelo
Sistema proprietário: QRλBEL

📌 Identidade do Sistema

QRλBEL representa a fusão de decisão quantitativa, automação institucional e identidade própria.
Um sistema projetado para precisão, controle, risco e performance.