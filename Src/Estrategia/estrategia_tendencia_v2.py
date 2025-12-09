import pandas as pd
import numpy as np

class EstrategiaTendenciaV2:
    def __init__(
        self,
        ema_curta=9,
        ema_longa=21,
        ema_macro=100,
        rsi_periodo=8,
        rsi_lim_compra=55,
        rsi_lim_venda=45,
        atr_periodo=10,
        atr_min_pct=0.15,
        rompimento_lookback=3,
        sl_atr=1.5,
        tp_atr=3.0,
        trailing_atr=0.9,
        debug=False
    ):
        self.ema_curta = ema_curta
        self.ema_longa = ema_longa
        self.ema_macro = ema_macro
        self.rsi_periodo = rsi_periodo
        self.rsi_lim_compra = rsi_lim_compra
        self.rsi_lim_venda = rsi_lim_venda
        self.atr_periodo = atr_periodo
        self.atr_min_pct = atr_min_pct
        self.rompimento_lookback = rompimento_lookback
        self.sl_atr = sl_atr
        self.tp_atr = tp_atr
        self.trailing_atr = trailing_atr
        self.debug = debug
        self.pip_unit = 0.1

    def calcular_emas(self, df):
        df["ema_curta"] = df["fechamento"].ewm(span=self.ema_curta, adjust=False).mean()
        df["ema_longa"] = df["fechamento"].ewm(span=self.ema_longa, adjust=False).mean()
        df["ema_macro"] = df["fechamento"].ewm(span=self.ema_macro, adjust=False).mean()
        return df

    def calcular_rsi(self, df):
        delta = df["fechamento"].diff()
        ganho = delta.clip(lower=0)
        perda = -delta.clip(upper=0)
        media_ganho = ganho.rolling(self.rsi_periodo).mean()
        media_perda = perda.rolling(self.rsi_periodo).mean()
        rs = media_ganho / media_perda
        df["rsi"] = 100 - (100 / (1 + rs))
        return df

    def calcular_atr(self, df):
        df["tr"] = df.apply(
            lambda row: max(
                row["maxima"] - row["minima"],
                abs(row["maxima"] - row["fechamento"]),
                abs(row["minima"] - row["fechamento"]),
            ),
            axis=1,
        )
        df["atr_pct"] = df["tr"].rolling(self.atr_periodo).mean() / df["fechamento"]
        df["atr_pct_normalizada"] = df["atr_pct"].apply(
            lambda x: max(x, self.atr_min_pct / 100)
        )
        return df

    def detectar_candles(self, df):
        df["candle_valido"] = (
            (df.get("martelo", 0) == 1)
            | (df.get("martelo_invertido", 0) == 1)
            | (df.get("engolfo_alta", 0) == 1)
            | (df.get("engolfo_baixa", 0) == 1)
            | (df.get("doji", 0) == 1)
            | (df.get("estrela_manha", 0) == 1)
            | (df.get("estrela_tarde", 0) == 1)
            | (df.get("pinbar_alta", 0) == 1)
            | (df.get("pinbar_baixa", 0) == 1)
        )
        return df

    def gerar_sinais(self, df):
        df = self.calcular_emas(df)
        df = self.calcular_rsi(df)
        df = self.calcular_atr(df)
        df = self.detectar_candles(df)

        tendencia_compra = (df["ema_curta"] > df["ema_longa"]) & (df["fechamento"] > df["ema_macro"])
        tendencia_venda = (df["ema_curta"] < df["ema_longa"]) & (df["fechamento"] < df["ema_macro"])

        rsi_compra = df["rsi"] > self.rsi_lim_compra
        rsi_venda = df["rsi"] < self.rsi_lim_venda

        df["atr_ok"] = df["atr_pct_normalizada"] > 0

        max_lookback = df["maxima"].rolling(self.rompimento_lookback).max().shift(1)
        min_lookback = df["minima"].rolling(self.rompimento_lookback).min().shift(1)
        rompimento_compra = df["fechamento"] > max_lookback
        rompimento_venda = df["fechamento"] < min_lookback

        candle_alta = (
            (df.get("martelo", 0) == 1)
            | (df.get("engolfo_alta", 0) == 1)
            | (df.get("estrela_manha", 0) == 1)
            | (df.get("pinbar_alta", 0) == 1)
        )
        candle_baixa = (
            (df.get("martelo_invertido", 0) == 1)
            | (df.get("engolfo_baixa", 0) == 1)
            | (df.get("estrela_tarde", 0) == 1)
            | (df.get("pinbar_baixa", 0) == 1)
        )

        cond_base_compra = tendencia_compra & rompimento_compra
        cond_base_venda = tendencia_venda & rompimento_venda

        df["signal_long"] = (cond_base_compra & df["atr_ok"] & (rsi_compra | candle_alta)).astype(int)
        df["signal_short"] = -(cond_base_venda & df["atr_ok"] & (rsi_venda | candle_baixa)).astype(int)

        df["sl_valor"] = df["fechamento"] - self.sl_atr * df["atr_pct_normalizada"] * df["fechamento"]
        df["tp_valor"] = df["fechamento"] + self.tp_atr * df["atr_pct_normalizada"] * df["fechamento"]
        df["trailing_valor"] = self.trailing_atr * df["atr_pct_normalizada"] * df["fechamento"]

        return df

class EstrategiaInstitucionalPro:
    def __init__(
        self,
        ema_curta=9,
        ema_longa=21,
        ema_macro=100,
        atr_periodo=14,
        atr_smoothing=0.2,
        desvio_vol_min=0.5,
        desvio_vol_max=3.0,
        min_range_factor=1.3,
        swing_lookback=5,
        fvg_lookback=3,
        sl_atr_factor=1.2,
        tp_factor=2.5,
        trailing_factor=1.3,
        debug=False
    ):
        self.ema_curta = ema_curta
        self.ema_longa = ema_longa
        self.ema_macro = ema_macro

        self.atr_periodo = atr_periodo
        self.atr_smoothing = atr_smoothing
        self.desvio_vol_min = desvio_vol_min
        self.desvio_vol_max = desvio_vol_max
        self.min_range_factor = min_range_factor

        self.swing_lookback = swing_lookback
        self.fvg_lookback = fvg_lookback

        self.sl_atr_factor = sl_atr_factor
        self.tp_factor = tp_factor
        self.trailing_factor = trailing_factor
        self.debug = debug

    # ===================== INDICADORES =====================

    def calcular_ema(self, df):
        df["ema_curta"] = df["fechamento"].ewm(span=self.ema_curta).mean()
        df["ema_longa"] = df["fechamento"].ewm(span=self.ema_longa).mean()
        df["ema_macro"] = df["fechamento"].ewm(span=self.ema_macro).mean()
        return df

    def calcular_atr(self, df):
        tr = np.maximum(df["maxima"] - df["minima"],
                        np.maximum(abs(df["maxima"] - df["fechamento"].shift()),
                                   abs(df["minima"] - df["fechamento"].shift())))
        atr_raw = tr.rolling(self.atr_periodo).mean()
        df["atr"] = atr_raw.ewm(alpha=self.atr_smoothing).mean()
        df["atr_pct"] = df["atr"] / df["fechamento"]
        return df

    def detectar_range(self, df):
        df["range_candle"] = df["maxima"] - df["minima"]
        df["range_media"] = df["range_candle"].rolling(20).mean()
        df["range_ok"] = df["range_candle"] > self.min_range_factor * df["range_media"]
        return df

    def detectar_swings(self, df):
        df["swing_high"] = df["maxima"].rolling(self.swing_lookback).max().shift(1)
        df["swing_low"] = df["minima"].rolling(self.swing_lookback).min().shift(1)
        return df

    def detectar_fvg(self, df):
        df["fvg_alta"] = (df["minima"].shift(1) > df["maxima"].shift(self.fvg_lookback))
        df["fvg_baixa"] = (df["maxima"].shift(1) < df["minima"].shift(self.fvg_lookback))
        return df

    # ===================== SINAIS =====================

    def gerar_sinais(self, df):
        df = self.calcular_ema(df)
        df = self.calcular_atr(df)
        df = self.detectar_range(df)
        df = self.detectar_swings(df)
        df = self.detectar_fvg(df)

        df["signal_long"] = 0
        df["signal_short"] = 0
        df["sl_valor"] = np.nan
        df["tp_valor"] = np.nan
        df["trailing_valor"] = np.nan

        # ===================== LÓGICA INSTITUCIONAL =====================

        tendencia_alta = (
            (df["ema_curta"] > df["ema_longa"]) &
            (df["ema_longa"] > df["ema_macro"])
        )

        tendencia_baixa = (
            (df["ema_curta"] < df["ema_longa"]) &
            (df["ema_longa"] < df["ema_macro"])
        )

        volatilidade_ok = (df["atr_pct"] > self.desvio_vol_min / 100) & \
                          (df["atr_pct"] < self.desvio_vol_max / 100)

        candle_impulso = df["range_ok"]

        # Retração:
        retracao_compra = df["fechamento"] <= df["ema_curta"]
        retracao_venda = df["fechamento"] >= df["ema_curta"]

        # BOS Interno:
        bos_alta = df["fechamento"] > df["swing_high"]
        bos_baixa = df["fechamento"] < df["swing_low"]

        # ===================== ENTRADAS LONG =====================

        long_cond = (
            tendencia_alta &
            retracao_compra &
            candle_impulso &
            volatilidade_ok &
            bos_alta
        )

        df.loc[long_cond, "signal_long"] = 1

        df.loc[long_cond, "sl_valor"] = (
            df["fechamento"] - df["atr"] * self.sl_atr_factor
        )

        df.loc[long_cond, "tp_valor"] = (
            df["fechamento"] + df["atr"] * self.tp_factor
        )

        df.loc[long_cond, "trailing_valor"] = (
            df["atr"] * self.trailing_factor
        )

        # ===================== ENTRADAS SHORT =====================

        short_cond = (
            tendencia_baixa &
            retracao_venda &
            candle_impulso &
            volatilidade_ok &
            bos_baixa
        )

        df.loc[short_cond, "signal_short"] = -1

        df.loc[short_cond, "sl_valor"] = (
            df["fechamento"] + df["atr"] * self.sl_atr_factor
        )

        df.loc[short_cond, "tp_valor"] = (
            df["fechamento"] - df["atr"] * self.tp_factor
        )

        df.loc[short_cond, "trailing_valor"] = (
            df["atr"] * self.trailing_factor
        )

        return df
