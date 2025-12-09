import pandas as pd
import numpy as np


class FeatureEngineering:
    """
    Gera todas as features usadas pela estratégia + labels para ML.
    Compatível com dados do MT5 exportados em CSV (OHLC).
    """

    def __init__(self,
                 ema_curta=8, ema_longa=20, ema_macro=100,
                 rsi_periodo=8, rsi_lim_compra=55, rsi_lim_venda=45,
                 atr_periodo=10, atr_min_pct=0.15, rompimento_lookback=4):
        
        self.ema_curta = ema_curta
        self.ema_longa = ema_longa
        self.ema_macro = ema_macro

        self.rsi_periodo = rsi_periodo
        self.rsi_lim_compra = rsi_lim_compra
        self.rsi_lim_venda = rsi_lim_venda

        self.atr_periodo = atr_periodo
        self.atr_min_pct = atr_min_pct
        self.rompimento_lookback = rompimento_lookback

    # ----------------------------------------------------------------------
    # PADRONIZA O NOME DAS COLUNAS (IMPORTANTE!)
    # ----------------------------------------------------------------------
    def padronizar_colunas(self, df):
        df = df.rename(columns={
            "open": "abertura",
            "high": "maxima",
            "low": "minima",
            "close": "fechamento",
            "volume": "volume",
            "time": "datetime"
        })
        return df

    # ----------------------------------------------------------------------
    # EMAS
    # ----------------------------------------------------------------------
    def calcular_emas(self, df):
        f = df["fechamento"]
        df["ema_curta"] = f.ewm(span=self.ema_curta, adjust=False).mean()
        df["ema_longa"] = f.ewm(span=self.ema_longa, adjust=False).mean()
        df["ema_macro"] = f.ewm(span=self.ema_macro, adjust=False).mean()
        return df

    # ----------------------------------------------------------------------
    # RSI OTIMIZADO
    # ----------------------------------------------------------------------
    def calcular_rsi(self, df):
        delta = df["fechamento"].diff()

        ganho = delta.clip(lower=0)
        perda = (-delta).clip(lower=0)

        media_ganho = ganho.ewm(alpha=1/self.rsi_periodo, adjust=False).mean()
        media_perda = perda.ewm(alpha=1/self.rsi_periodo, adjust=False).mean()

        rs = media_ganho / media_perda
        df["rsi"] = 100 - (100 / (1 + rs))

        df["rsi"].fillna(50, inplace=True)
        return df

    # ----------------------------------------------------------------------
    # ATR PADRONIZADO
    # ----------------------------------------------------------------------
    def calcular_atr(self, df):
        close_shift = df["fechamento"].shift(1).fillna(df["fechamento"])

        tr1 = df["maxima"] - df["minima"]
        tr2 = (df["maxima"] - close_shift).abs()
        tr3 = (df["minima"] - close_shift).abs()

        df["tr"] = np.maximum.reduce([tr1, tr2, tr3])

        atr = df["tr"].rolling(self.atr_periodo).mean()
        df["atr"] = atr.fillna(method="bfill")

        df["atr_pct"] = (df["atr"] / df["fechamento"]).replace([np.inf, -np.inf], 0)

        min_pct = self.atr_min_pct / 100
        df["atr_pct_normalizada"] = df["atr_pct"].clip(lower=min_pct)

        df["atr_ok"] = df["atr_pct"] > min_pct
        return df

    # ----------------------------------------------------------------------
    # PADRÕES DE CANDLE – SIMPLIFICADOS E AUTOMÁTICOS
    # ----------------------------------------------------------------------
    def candle_patterns(self, df):

        corpo = (df["fechamento"] - df["abertura"]).abs()
        pavio_sup = df["maxima"] - df[["fechamento", "abertura"]].max(axis=1)
        pavio_inf = df[["fechamento", "abertura"]].min(axis=1) - df["minima"]
        range_total = df["maxima"] - df["minima"]

        df["pinbar_alta"] = (
            (pavio_inf > 2 * corpo) &
            (corpo < range_total * 0.3)
        ).astype(int)

        df["pinbar_baixa"] = (
            (pavio_sup > 2 * corpo) &
            (corpo < range_total * 0.3)
        ).astype(int)

        df["candle_alta"] = (df["pinbar_alta"] == 1).astype(int)
        df["candle_baixa"] = (df["pinbar_baixa"] == 1).astype(int)

        return df

    # ----------------------------------------------------------------------
    # ROMPIMENTOS (LOOKBACK)
    # ----------------------------------------------------------------------
    def rompimentos(self, df):
        df["max_lb"] = df["maxima"].rolling(self.rompimento_lookback).max().shift(1)
        df["min_lb"] = df["minima"].rolling(self.rompimento_lookback).min().shift(1)

        df["romp_compra"] = (df["fechamento"] > df["max_lb"]).astype(int)
        df["romp_venda"] = (df["fechamento"] < df["min_lb"]).astype(int)

        return df

    # ----------------------------------------------------------------------
    # FEEDBACK DA ESTRATÉGIA = LABEL PARA MACHINE LEARNING
    # ----------------------------------------------------------------------
    def gerar_labels(self, df):

        # FUTURE RETURN — alvo do modelo
        df["future_return"] = df["fechamento"].shift(-1) - df["fechamento"]
        df["future_pct"] = df["future_return"] / df["fechamento"]

        df["target"] = 0
        df.loc[df["future_return"] > 0, "target"] = 1
        df.loc[df["future_return"] < 0, "target"] = -1

        return df

    # ----------------------------------------------------------------------
    # PROCESSAMENTO COMPLETO
    # ----------------------------------------------------------------------
    def processar(self, df):
        df = self.padronizar_colunas(df)

        df = self.calcular_emas(df)
        df = self.calcular_rsi(df)
        df = self.calcular_atr(df)
        df = self.candle_patterns(df)
        df = self.rompimentos(df)
        df = self.gerar_labels(df)

        df = df.dropna().reset_index(drop=True)
        return df

    # ----------------------------------------------------------------------
    # CARREGAR E SALVAR
    # ----------------------------------------------------------------------
    def processar_arquivo(self, path_csv, salvar_path=None):

        df = pd.read_csv(path_csv, parse_dates=["time", "datetime"], infer_datetime_format=True)
        df = self.processar(df)

        if salvar_path:
            df.to_csv(salvar_path, index=False)

        return df
