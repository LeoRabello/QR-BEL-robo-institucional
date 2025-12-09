# =========================================================
# src/plots.py — versão PROFISSIONAL com Plotly (dark mode)
# =========================================================

import numpy as np
import pandas as pd
import plotly.graph_objs as go
import plotly.express as px


# ---------------------------------------------------------
# 1. Equity Curve + Drawdown
# ---------------------------------------------------------
def plot_equity_curve(next_returns, y_pred, title="Equity Curve"):
    pnl = np.where(y_pred == 1, next_returns, 
          np.where(y_pred == -1, -next_returns, 0))

    equity = pnl.cumsum()
    drawdown = equity - np.maximum.accumulate(equity)

    fig = go.Figure()
    fig.add_trace(go.Scatter(y=equity, mode="lines", name="Equity"))
    fig.add_trace(go.Scatter(y=drawdown, mode="lines", name="Drawdown"))
    fig.update_layout(
        template="plotly_dark",
        title=title,
        xaxis_title="Index",
        yaxis_title="Value"
    )
    fig.show()

    return pnl, equity, drawdown


# ---------------------------------------------------------
# 2. Distribuição dos Sinais
# ---------------------------------------------------------
def plot_signal_distribution(y_pred):
    df = pd.DataFrame({"signal": y_pred})
    fig = px.histogram(df, x="signal", template="plotly_dark", 
                       title="Distribuição dos Sinais", nbins=3)
    fig.show()

# ---------------------------------------------------------
# 4. Scatter: Previsão × Retorno Futuro
# ---------------------------------------------------------
def plot_predictions_vs_return(y_pred, future_returns, title="Predição vs Retorno Futuro"):
    df = pd.DataFrame({
        "pred": y_pred,
        "future_return": future_returns
    })

    fig = px.scatter(
        df, x=df.index, y="future_return", 
        color="pred", template="plotly_dark",
        title=title
    )
    fig.show()


# ---------------------------------------------------------
# 5. Histogramas de Retorno por classe
# ---------------------------------------------------------
def plot_return_hist_per_class(y_pred, future_returns):
    df = pd.DataFrame({"pred": y_pred, "future_return": future_returns})
    fig = px.histogram(df, x="future_return", color="pred",
                       template="plotly_dark", 
                       title="Distribuição de Retornos por Classe")
    fig.show()


# ---------------------------------------------------------
# 6. Feature Importance (Tree models)
# ---------------------------------------------------------
def plot_feature_importance(model, feature_names, top_n=25):
    if not hasattr(model, "feature_importances_"):
        raise ValueError("Modelo não possui attribute feature_importances_.")

    importances = model.feature_importances_
    idx = np.argsort(importances)[-top_n:]

    df = pd.DataFrame({
        "feature": np.array(feature_names)[idx],
        "importance": importances[idx]
    }).sort_values("importance", ascending=False)

    fig = px.bar(df, x="importance", y="feature", 
                 orientation="h", template="plotly_dark",
                 title="Top Feature Importances")
    fig.show()


# ---------------------------------------------------------
# 8. Rolling Sharpe Ratio
# ---------------------------------------------------------
def plot_rolling_sharpe(pnl, window=200):
    eps = 1e-9
    rolling_mean = pd.Series(pnl).rolling(window).mean()
    rolling_std = pd.Series(pnl).rolling(window).std() + eps
    sharpe = rolling_mean / rolling_std

    fig = go.Figure()
    fig.add_trace(go.Scatter(y=sharpe, mode="lines", name="Sharpe"))
    fig.update_layout(
        template="plotly_dark",
        title=f"Rolling Sharpe ({window})",
        xaxis_title="Index",
        yaxis_title="Sharpe"
    )
    fig.show()
