# ============================================================
#  DASHBOARD PREMIUM — QRλBEL INSTITUCIONAL
# ============================================================

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import os
import time

# ------------------------------------------------------------
# CONFIG INICIAL
# ------------------------------------------------------------

st.set_page_config(
    page_title="QRλBEL — Painel Institucional",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ------------------------------------------------------------
# AUTO REFRESH UNIVERSAL
# ------------------------------------------------------------

def auto_refresh(segundos=3, key="refresh_key"):
    now = int(time.time())
    last = st.session_state.get(key, now)
    if now - last >= segundos:
        st.session_state[key] = now
        st.write(
            f"<meta http-equiv='refresh' content='{segundos}'>",
            unsafe_allow_html=True
        )

auto_refresh(3)

# ------------------------------------------------------------
# IDENTIDADE VISUAL QRλBEL (PREMIUM)
# ------------------------------------------------------------

st.markdown("""
<style>
body {
    background-color: #0e1117;
}

.block-container {
    padding-top: 1rem;
}

h1, h2, h3 {
    color: #00f5ff;
    font-weight: bold;
}

.card {
    background-color: #161b22;
    border-radius: 14px;
    padding: 18px;
    border: 1px solid #00f5ff40;
    text-align: center;
}

.card-title {
    font-size: 14px;
    color: #8b949e;
}

.card-value {
    font-size: 26px;
    font-weight: bold;
    color: #00f5ff;
}
</style>
""", unsafe_allow_html=True)

# ------------------------------------------------------------
# HEADER
# ------------------------------------------------------------

st.markdown(
    "<h1 style='text-align:center;'>🤖 QRλBEL — Painel Institucional de Trading</h1>",
    unsafe_allow_html=True
)

st.markdown(
    "<p style='text-align:center;'>Sistema Proprietário • Monitoramento Profissional em Tempo Real</p>",
    unsafe_allow_html=True
)

st.divider()

# ------------------------------------------------------------
# CAMINHOS DOS LOGS
# ------------------------------------------------------------

BASE_PATH = "Logs/XAUUSD"

FILE_SIGNALS = f"{BASE_PATH}/signals_raw.csv"
FILE_ENTRIES = f"{BASE_PATH}/entries.csv"
FILE_CLOSED = f"{BASE_PATH}/closed_trades.csv"

# ------------------------------------------------------------
# FUNÇÃO DE LEITURA SEGURA
# ------------------------------------------------------------

@st.cache_data(ttl=2)
def load_csv(path):
    if not os.path.exists(path):
        return pd.DataFrame()
    try:
        return pd.read_csv(path)
    except:
        return pd.DataFrame()

df_signals = load_csv(FILE_SIGNALS)
df_entries = load_csv(FILE_ENTRIES)
df_trades = load_csv(FILE_CLOSED)

# ------------------------------------------------------------
# KPIs AVANÇADOS
# ------------------------------------------------------------

def calcular_kpis(df):
    if df.empty:
        return {
            "total": 0,
            "winrate": 0,
            "lucro": 0,
            "maxdd": 0,
            "expectancy": 0,
            "pf": 0,
            "media_win": 0,
            "media_loss": 0
        }

    pnl = df["pnl"]
    lucro = pnl.sum()

    wins = pnl[pnl > 0]
    losses = pnl[pnl < 0]

    winrate = len(wins) / len(df) * 100
    expectancy = pnl.mean()
    pf = wins.sum() / abs(losses.sum()) if abs(losses.sum()) > 0 else 0

    equity = pnl.cumsum()
    maxdd = (np.maximum.accumulate(equity) - equity).max()

    return {
        "total": len(df),
        "winrate": winrate,
        "lucro": lucro,
        "maxdd": maxdd,
        "expectancy": expectancy,
        "pf": pf,
        "media_win": wins.mean() if len(wins) else 0,
        "media_loss": losses.mean() if len(losses) else 0
    }

kpis = calcular_kpis(df_trades)

# ------------------------------------------------------------
# ABAS DO DASHBOARD
# ------------------------------------------------------------

tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Visão Geral",
    "📈 Performance",
    "📡 Sinais",
    "📘 Trades"
])

# ============================================================
# 📊 ABA 1 — VISÃO GERAL (CARDS)
# ============================================================

with tab1:

    c1, c2, c3, c4 = st.columns(4)

    c1.markdown(f"""
    <div class="card">
        <div class="card-title">TOTAL TRADES</div>
        <div class="card-value">{kpis['total']}</div>
    </div>
    """, unsafe_allow_html=True)

    c2.markdown(f"""
    <div class="card">
        <div class="card-title">WIN RATE</div>
        <div class="card-value">{kpis['winrate']:.2f}%</div>
    </div>
    """, unsafe_allow_html=True)

    c3.markdown(f"""
    <div class="card">
        <div class="card-title">LUCRO TOTAL</div>
        <div class="card-value">${kpis['lucro']:.2f}</div>
    </div>
    """, unsafe_allow_html=True)

    c4.markdown(f"""
    <div class="card">
        <div class="card-title">MAX DRAWDOWN</div>
        <div class="card-value">${kpis['maxdd']:.2f}</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("")

    c5, c6, c7, c8 = st.columns(4)

    c5.markdown(f"""
    <div class="card">
        <div class="card-title">EXPECTANCY</div>
        <div class="card-value">${kpis['expectancy']:.2f}</div>
    </div>
    """, unsafe_allow_html=True)

    c6.markdown(f"""
    <div class="card">
        <div class="card-title">PROFIT FACTOR</div>
        <div class="card-value">{kpis['pf']:.2f}</div>
    </div>
    """, unsafe_allow_html=True)

    c7.markdown(f"""
    <div class="card">
        <div class="card-title">MÉDIA WIN</div>
        <div class="card-value">${kpis['media_win']:.2f}</div>
    </div>
    """, unsafe_allow_html=True)

    c8.markdown(f"""
    <div class="card">
        <div class="card-title">MÉDIA LOSS</div>
        <div class="card-value">${kpis['media_loss']:.2f}</div>
    </div>
    """, unsafe_allow_html=True)

# ============================================================
# 📈 ABA 2 — PERFORMANCE
# ============================================================

with tab2:

    st.subheader("📈 Curva de Capital")

    if df_trades.empty:
        st.info("Nenhum trade registrado.")
    else:
        equity = df_trades["pnl"].cumsum()

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            y=equity,
            mode="lines",
            line=dict(width=3),
            name="Equity"
        ))

        fig.update_layout(template="plotly_dark", height=420)
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("📊 Distribuição de Retornos")

    if not df_trades.empty:
        fig2 = go.Figure()
        fig2.add_trace(go.Histogram(x=df_trades["pnl"]))
        fig2.update_layout(template="plotly_dark", height=300)
        st.plotly_chart(fig2, use_container_width=True)

# ============================================================
# 📡 ABA 3 — SINAIS
# ============================================================

with tab3:

    st.subheader("📡 Últimos Sinais")

    if df_signals.empty:
        st.info("Nenhum sinal disponível.")
    else:
        st.dataframe(df_signals.tail(30), use_container_width=True)

# ============================================================
# 📘 ABA 4 — TRADES
# ============================================================

with tab4:

    st.subheader("📘 Trades Fechados")

    if df_trades.empty:
        st.info("Nenhum trade fechado.")
    else:
        st.dataframe(df_trades.tail(50), use_container_width=True)

# ------------------------------------------------------------
# RODAPÉ
# ------------------------------------------------------------

st.divider()

st.markdown(
    "<p style='text-align:center;'>QRλBEL — Sistema Proprietário de Trading Algorítmico</p>",
    unsafe_allow_html=True
)

st.markdown(
    "<p style='text-align:center;'>Desenvolvido por Leonardo Rabelo • Uso Educacional e Experimental</p>",
    unsafe_allow_html=True
)
