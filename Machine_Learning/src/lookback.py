import numpy as np
import pandas as pd

def create_lookback_dataset(df, feature_cols, target_col, lookback=50):
    """
    Cria dataset no formato supervisado (X, y) com janelas temporais.

    Parâmetros:
    ----------
    df : pd.DataFrame
        Dataframe já processado com features.
    feature_cols : list
        Lista das colunas usadas como entrada do modelo.
    target_col : str
        Nome da coluna usada como target.
    lookback : int
        Quantidade de candles anteriores usados como janela.

    Retorno:
    -------
    X : np.array  -> shape = (samples, lookback, features)
    y : np.array  -> shape = (samples,)
    """

    assert all(col in df.columns for col in feature_cols), "Coluna de feature inexistente!"
    assert target_col in df.columns, "Coluna alvo inexistente!"

    X, y = [], []

    for i in range(len(df) - lookback):
        janela = df[feature_cols].iloc[i:i + lookback].values
        alvo = df[target_col].iloc[i + lookback]

        X.append(janela)
        y.append(alvo)

    return np.array(X), np.array(y)
