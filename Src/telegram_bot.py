# ============================================================
#  TELEGRAM BOT – VERSÃO INSTITUCIONAL PRO 🔵 (PAINEL COMPLETO)
# ============================================================

import requests
import json
import os
from datetime import datetime


# ------------------------------------------------------------
#  CONFIG – LEITURA AUTOMÁTICA DO config.json
# ------------------------------------------------------------
CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")

try:
    with open(CONFIG_PATH, "r") as f:
        config = json.load(f)

        TELEGRAM_TOKEN = config["TELEGRAM"]["TOKEN"]
        TELEGRAM_CHAT_ID = config["TELEGRAM"]["CHAT_ID"]

        # ✅ NOVO — INTERVALO DO HEARTBEAT PELO CONFIG
        HEARTBEAT_MINUTOS = config["ROBO"].get("HEARTBEAT_MINUTOS", 30)

except Exception as e:
    TELEGRAM_TOKEN = None
    TELEGRAM_CHAT_ID = None
    HEARTBEAT_MINUTOS = 30
    print(f"\n⚠️ Erro ao carregar config.json para Telegram: {e}\n")


# ------------------------------------------------------------
#  FUNÇÃO CENTRAL – ENVIO SEGURO
# ------------------------------------------------------------
def _send(message: str):
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        print("⚠️ Telegram desativado (faltando token ou chat_id).")
        return

    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "HTML"
    }

    try:
        requests.post(url, data=payload, timeout=5)
    except Exception as e:
        print(f"⚠️ Falha ao enviar Telegram: {e}")


# ------------------------------------------------------------
#  TIMESTAMP PADRÃO
# ------------------------------------------------------------
def _now():
    return datetime.now().strftime("%d/%m %H:%M:%S")


# ------------------------------------------------------------
#  MENSAGENS PADRÃO INSTITUCIONAIS
# ------------------------------------------------------------
def info(msg: str):
    _send(f"ℹ️ <b>INFO</b>\n{msg}\n⏱ {_now()}")


def alerta(msg: str):
    _send(f"⚠️ <b>ALERTA</b>\n{msg}\n⏱ {_now()}")


def sucesso(msg: str):
    _send(f"✅ <b>SUCESSO</b>\n{msg}\n⏱ {_now()}")


def erro(msg: str):
    _send(f"❌ <b>ERRO</b>\n{msg}\n⏱ {_now()}")


# ------------------------------------------------------------
#  STARTUP — ROBÔ ATIVADO ✅
# ------------------------------------------------------------
def robo_ativado(ativo, timeframe, saldo, risco_pct):
    _send(
        f"🚀 <b>ROBÔ ATIVADO COM SUCESSO</b>\n\n"
        f"📊 Ativo: <b>{ativo}</b>\n"
        f"⏱ Timeframe: <b>M{timeframe}</b>\n"
        f"💰 Saldo Inicial: <b>{saldo:.2f}</b>\n"
        f"⚙️ Risco por trade: <b>{risco_pct * 100:.2f}%</b>\n\n"
        f"✅ Status: <b>ONLINE</b>\n"
        f"🕒 Início: {_now()}"
    )


# ------------------------------------------------------------
#  SHUTDOWN — ROBÔ DESATIVADO 🛑
# ------------------------------------------------------------
def robo_desativado(ativo, timeframe, tempo_online):
    _send(
        f"🛑 <b>ROBÔ DESATIVADO</b>\n\n"
        f"📊 Ativo: <b>{ativo}</b>\n"
        f"⏱ Timeframe: <b>M{timeframe}</b>\n"
        f"⏳ Tempo Online: <b>{tempo_online}</b>\n\n"
        f"✅ Encerramento seguro\n"
        f"🕒 Fim: {_now()}"
    )


# ------------------------------------------------------------
#  MENSAGENS DE TRADING
# ------------------------------------------------------------
def abertura_trade(tipo, volume, preco, sl=None, tp=None):
    _send(
        f"🚀 <b>NOVA ENTRADA</b>\n"
        f"Tipo: <b>{tipo}</b>\n"
        f"Lote: <b>{volume}</b>\n"
        f"Preço: <b>{preco}</b>\n"
        f"SL: <b>{sl}</b>\n"
        f"TP: <b>{tp}</b>\n"
        f"⏱ {_now()}"
    )


def fechamento_trade(tipo, lucro, preco):
    emoji = "🟢" if lucro > 0 else "🔴"
    _send(
        f"{emoji} <b>TRADE FECHADO</b>\n"
        f"Tipo: <b>{tipo}</b>\n"
        f"Resultado: <b>{lucro:.2f}$</b>\n"
        f"Fechado em: <b>{preco}</b>\n"
        f"⏱ {_now()}"
    )


def aviso_sinal(tipo, motivo):
    _send(
        f"📡 <b>SINAL GERADO</b> — {tipo}\n"
        f"Motivo: <i>{motivo}</i>\n"
        f"⏱ {_now()}"
    )


# ------------------------------------------------------------
#  ✅ HEARTBEAT CONTROLADO PELO CONFIG
# ------------------------------------------------------------
def heartbeat():
    _send(
        f"💓 <b>ROBÔ ATIVO</b>\n"
        f"⏱ {_now()}\n"
        f"⏳ Intervalo: {HEARTBEAT_MINUTOS} min"
    )


# ------------------------------------------------------------
#  ✅ PAINEL DE CONTROLE — STATUS DO ROBÔ
# ------------------------------------------------------------
def status_robo(
    ativo: str,
    timeframe: int,
    ultimo_candle,
    ultimo_trade,
    posicoes_abertas: int,
    saldo: float,
    equity: float
):
    _send(
        f"🤖 <b>STATUS DO ROBÔ QRλBEL</b>\n\n"
        f"📊 Ativo: <b>{ativo}</b>\n"
        f"⏱ Timeframe: <b>M{timeframe}</b>\n"
        f"🕒 Último Candle: <b>{ultimo_candle}</b>\n\n"
        f"📌 Posições Abertas: <b>{posicoes_abertas}</b>\n"
        f"💰 Saldo: <b>{saldo:.2f}</b>\n"
        f"⚖️ Equity: <b>{equity:.2f}</b>\n\n"
        f"🧾 Último Trade: <b>{ultimo_trade if ultimo_trade else 'Nenhum ainda'}</b>\n"
        f"⏱ {_now()}"
    )


# ------------------------------------------------------------
#  ✅ RESUMO DIÁRIO (PRONTO PARA O MAIN)
# ------------------------------------------------------------
def resumo_diario(trades, lucro_total, win_rate, drawdown):
    _send(
        f"📊 <b>RESUMO DIÁRIO DO ROBÔ QRλBEL</b>\n\n"
        f"📌 Trades do Dia: <b>{trades}</b>\n"
        f"💰 Lucro/Prejuízo: <b>{lucro_total:.2f}$</b>\n"
        f"🎯 Taxa de Acerto: <b>{win_rate:.2f}%</b>\n"
        f"📉 Drawdown Máx: <b>{drawdown:.2f}%</b>\n\n"
        f"✅ Relatório gerado automaticamente\n"
        f"⏱ {_now()}"
    )
