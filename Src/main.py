import json
import time
import os
import sys
import pandas as pd
import MetaTrader5 as mt5
from datetime import datetime, timedelta, date

from Estrategia.estrategia_institucional import EstrategiaInstitucionalPro

from telegram_bot import (
    info,
    alerta,
    sucesso,
    erro,
    abertura_trade,
    fechamento_trade,
    aviso_sinal,
    heartbeat,
    status_robo,
    robo_ativado,
    robo_desativado,
    resumo_diario
)

# =============================================================
# 1 — CARREGAR CONFIG.JSON
# =============================================================
def carregar_config():
    with open("config.json", "r") as f:
        return json.load(f)

# =============================================================
# 2 — INICIALIZAR MT5
# =============================================================
def iniciar_mt5(config):
    path = config["MT5"]["PATH"]
    login = config["MT5"]["LOGIN"]
    server = config["MT5"]["SERVER"]

    print("🔵 Inicializando MetaTrader 5...")

    if not mt5.initialize(path):
        raise RuntimeError(f"Erro ao iniciar MT5: {mt5.last_error()}")

    if not mt5.login(login, server=server):
        raise RuntimeError(f"Erro ao logar MT5: {mt5.last_error()}")

    print("✅ MT5 conectado com sucesso!")
    sucesso("MT5 conectado com sucesso!")

# =============================================================
# 3 — CARREGAR DADOS
# =============================================================
def obter_dados_ativos(ativo, timeframe, n_candles=3000):

    timeframe_map = {
        1: mt5.TIMEFRAME_M1,
        5: mt5.TIMEFRAME_M5,
        15: mt5.TIMEFRAME_M15,
        30: mt5.TIMEFRAME_M30,
        60: mt5.TIMEFRAME_H1
    }

    tf = timeframe_map.get(timeframe)
    dados = mt5.copy_rates_from_pos(ativo, tf, 0, n_candles)

    df = pd.DataFrame(dados)

    df.rename(columns={
        "open": "abertura",
        "high": "maxima",
        "low": "minima",
        "close": "fechamento",
        "real_volume": "volume"
    }, inplace=True)

    df["tempo"] = pd.to_datetime(df["time"], unit="s")
    return df

# =============================================================
# 4 — ORDEM STOP
# =============================================================
def enviar_ordem_stop(ativo, tipo, entry, sl, tp, volume, magic):

    tipo_ordem = mt5.ORDER_TYPE_BUY_STOP if tipo == "buy" else mt5.ORDER_TYPE_SELL_STOP

    requisicao = {
        "action": mt5.TRADE_ACTION_PENDING,
        "symbol": ativo,
        "type": tipo_ordem,
        "price": entry,
        "sl": sl,
        "tp": tp,
        "volume": volume,
        "magic": magic,
        "deviation": 20,
        "type_filling": mt5.ORDER_FILLING_FOK
    }

    resultado = mt5.order_send(requisicao)

    if resultado.retcode != mt5.TRADE_RETCODE_DONE:
        erro(f"Falha ao enviar ordem STOP ({tipo.upper()}): {resultado.comment}")
        return False

    sucesso(f"Ordem STOP enviada: {tipo.upper()} | Lote={volume}")
    return True

# =============================================================
# 5 — LOTE PELO RISCO
# =============================================================
def calcular_lote_risco(preco, sl, risco_pct, saldo, lot_min, lot_max):

    risco_valor = saldo * risco_pct
    stop_distance = abs(preco - sl)

    if stop_distance == 0:
        return 0

    lot = risco_valor / stop_distance
    lot = max(lot_min, min(lot, lot_max))

    return round(lot, 2)

# =============================================================
# 6 — LOOP PRINCIPAL FINAL
# =============================================================
def loop_principal(config, inicio_robo):

    ativo = config["ROBO"]["ativo"]
    timeframe = config["ROBO"]["timeframe"]
    magic = config["ROBO"]["MAGIC_NUMBER"]

    risk_pct = config["ROBO"]["RISK_PCT"]
    lot_min = config["ROBO"]["LOT_MIN"]
    lot_max = config["ROBO"]["LOT_MAX"]
    max_trades_dia = config["ROBO"]["MAX_TRADES_DIA"]
    drawdown_max = config["ROBO"]["DRAWDOWN_MAXIMO"]

    # ✅ BLINDADO CONTRA KeyError
    heartbeat_minutos = config["ROBO"].get("HEARTBEAT_MINUTOS", 30)

    rr = config["ESTRATEGIA"]["RR_TARGET"]

    estrategia = EstrategiaInstitucionalPro()

    ultima_vela = None
    ultimo_trade = None
    ultimo_heartbeat = datetime.now()

    data_atual = date.today()
    saldo_inicio_dia = mt5.account_info().balance

    trades_hoje = 0
    lucro_hoje = 0
    ganhos = 0
    perdas = 0

    historico_posicoes = set()

    info(f"⏳ Heartbeat configurado para {heartbeat_minutos} minutos.")

    while True:

        try:
            # 🔄 RESET DIÁRIO + RESUMO
            if date.today() != data_atual:

                win_rate = (ganhos / trades_hoje * 100) if trades_hoje > 0 else 0
                drawdown_pct = abs((lucro_hoje / saldo_inicio_dia) * 100)

                resumo_diario(trades_hoje, lucro_hoje, win_rate, drawdown_pct)

                data_atual = date.today()
                saldo_inicio_dia = mt5.account_info().balance

                trades_hoje = 0
                lucro_hoje = 0
                ganhos = 0
                perdas = 0

                info("🔄 Novo dia iniciado — Contadores resetados.")

            df = obter_dados_ativos(ativo, timeframe)
            ultima = df.iloc[-1]["tempo"]
            preco_atual = df.iloc[-1]["fechamento"]

            print(f"📡 QRλBEL ONLINE | {ativo} M{timeframe} | {preco_atual:.2f}")

            # ✅ HEARTBEAT
            if datetime.now() - ultimo_heartbeat > timedelta(minutes=heartbeat_minutos):
                heartbeat()
                ultimo_heartbeat = datetime.now()

            # =========================================================
            # ✅ FECHAMENTO AUTOMÁTICO
            # =========================================================
            posicoes = mt5.positions_get()
            abertas_ids = {p.ticket for p in posicoes} if posicoes else set()

            fechadas = historico_posicoes - abertas_ids

            for ticket in fechadas:
                deals = mt5.history_deals_get(ticket=ticket)
                if deals:
                    lucro = sum(d.profit for d in deals)
                    tipo = "BUY" if deals[-1].type == mt5.ORDER_TYPE_BUY else "SELL"
                    preco = deals[-1].price

                    fechamento_trade(tipo, lucro, preco)

                    lucro_hoje += lucro
                    if lucro > 0:
                        ganhos += 1
                    else:
                        perdas += 1

            historico_posicoes = abertas_ids

            # =========================================================
            # ✅ BLOQUEIO POR DRAWDOWN
            # =========================================================
            if abs(lucro_hoje) > saldo_inicio_dia * drawdown_max:
                alerta("🛑 DRAWDOWN DIÁRIO MÁXIMO ATINGIDO — ROBÔ PAUSADO")
                time.sleep(600)
                continue

            # =========================================================
            # ✅ EXECUÇÃO POR CANDLE
            # =========================================================
            if ultima_vela is None:
                ultima_vela = ultima

            if ultima > ultima_vela:

                ultima_vela = ultima

                saldo = mt5.account_info().balance
                equity = mt5.account_info().equity
                posicoes_abertas = len(mt5.positions_get() or [])

                status_robo(
                    ativo=ativo,
                    timeframe=timeframe,
                    ultimo_candle=ultima,
                    ultimo_trade=ultimo_trade,
                    posicoes_abertas=posicoes_abertas,
                    saldo=saldo,
                    equity=equity
                )

                if trades_hoje >= max_trades_dia:
                    alerta("🚫 LIMITE DIÁRIO DE TRADES ATINGIDO")
                    time.sleep(60)
                    continue

                df_sinais = estrategia.gerar_sinais(df)
                sinal = df_sinais.iloc[-1]

                # ✅ COMPRA
                if sinal["signal_long"] == 1:

                    entry = sinal["fechamento"]
                    sl = sinal["sl_valor"]
                    tp = entry + (abs(entry - sl) * rr)

                    lote = calcular_lote_risco(entry, sl, risk_pct, saldo, lot_min, lot_max)

                    aviso_sinal("BUY", f"Entry={entry} | SL={sl} | TP={tp}")

                    if enviar_ordem_stop(ativo, "buy", entry, sl, tp, lote, magic):
                        abertura_trade("BUY", lote, entry, sl, tp)
                        ultimo_trade = "BUY"
                        trades_hoje += 1

                # ✅ VENDA
                elif sinal["signal_short"] == -1:

                    entry = sinal["fechamento"]
                    sl = sinal["sl_valor"]
                    tp = entry - (abs(sl - entry) * rr)

                    lote = calcular_lote_risco(entry, sl, risk_pct, saldo, lot_min, lot_max)

                    aviso_sinal("SELL", f"Entry={entry} | SL={sl} | TP={tp}")

                    if enviar_ordem_stop(ativo, "sell", entry, sl, tp, lote, magic):
                        abertura_trade("SELL", lote, entry, sl, tp)
                        ultimo_trade = "SELL"
                        trades_hoje += 1

            time.sleep(1)

        except Exception as e:
            erro(f"Erro no loop principal: {e}")
            time.sleep(5)

# =============================================================
# 7 — MAIN
# =============================================================
if __name__ == "__main__":

    inicio_robo = datetime.now()

    cfg = carregar_config()
    iniciar_mt5(cfg)

    ativo = cfg["ROBO"]["ativo"]
    timeframe = cfg["ROBO"]["timeframe"]
    risk_pct = cfg["ROBO"]["RISK_PCT"]

    saldo_inicial = mt5.account_info().balance

    robo_ativado(ativo, timeframe, saldo_inicial, risk_pct)

    try:
        loop_principal(cfg, inicio_robo)

    except KeyboardInterrupt:

        fim_robo = datetime.now()
        tempo_online = str(fim_robo - inicio_robo).split(".")[0]

        robo_desativado(ativo, timeframe, tempo_online)
        mt5.shutdown()
        sys.exit()
