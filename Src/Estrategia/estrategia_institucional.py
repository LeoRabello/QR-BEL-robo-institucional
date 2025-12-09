import pandas as pd
import numpy as np


class EstrategiaInstitucionalPro:

    # -------------------------------
    # PARÂMETROS INSTITUCIONAIS
    # -------------------------------
    LOOKBACK_BOS = 10
    LOOKBACK_FVG = 5
    LOOKBACK_SWING = 8
    ATR_Z_THRESHOLD = -0.15      # volatilidade mínima
    DISPLACEMENT_THR = 0.65      # força mínima da vela institucional
    RR_TARGET = 2.4              # take profit institucional
    TRAIL_MULT = 1.8             # trailing ATR dinâmico

    # -----------------------------------------
    # 1. SWING HIGH / SWING LOW
    # -----------------------------------------
    def detectar_swings(self, df):
        df["swing_high"] = df["maxima"].rolling(self.LOOKBACK_SWING).max().shift(1)
        df["swing_low"] = df["minima"].rolling(self.LOOKBACK_SWING).min().shift(1)

        df["swing_high"] = df["swing_high"].bfill()
        df["swing_low"] = df["swing_low"].bfill()

        return df

    # -----------------------------------------
    # 2. BOS — Break of Structure institucional
    # -----------------------------------------
    def detectar_bos(self, df):
        highs = df["maxima"]
        lows = df["minima"]

        df["bos_alta"] = highs > highs.shift(1).rolling(5).max()
        df["bos_baixa"] = lows < lows.shift(1).rolling(5).min()

        df["bos_alta"] = df["bos_alta"].fillna(False)
        df["bos_baixa"] = df["bos_baixa"].fillna(False)

        return df

    # -----------------------------------------
    # 3. FVG — Fair Value Gap
    # -----------------------------------------
    def detectar_fvg(self, df):
        df["fvg_alta"] = df["minima"] > df["maxima"].shift(2)
        df["fvg_baixa"] = df["maxima"] < df["minima"].shift(2)

        df[["fvg_alta", "fvg_baixa"]] = df[["fvg_alta", "fvg_baixa"]].fillna(False)

        return df

    # -----------------------------------------
    # 4. Tendência — institucional
    # -----------------------------------------
    def filtros_tendencia(self, df):

        df["ema_9"] = df["fechamento"].ewm(span=9).mean()
        df["ema_21"] = df["fechamento"].ewm(span=21).mean()
        df["ema_50"] = df["fechamento"].ewm(span=50).mean()

        df["trend_up"] = (df["ema_9"] > df["ema_21"]) & (df["ema_21"] > df["ema_50"])
        df["trend_down"] = (df["ema_9"] < df["ema_21"]) & (df["ema_21"] < df["ema_50"])

        df["trend_up"] = df["trend_up"].fillna(False)
        df["trend_down"] = df["trend_down"].fillna(False)

        return df

    # -----------------------------------------
    # 5. Volatilidade — ATR Z-Score
    # -----------------------------------------
    def filtro_volatilidade(self, df):

        if "atr" not in df.columns:
            df["atr"] = df["maxima"] - df["minima"]

        df["atr_z"] = (
            (df["atr"] - df["atr"].rolling(50).mean()) /
            df["atr"].rolling(50).std()
        )

        df["vol_ok"] = df["atr_z"] > self.ATR_Z_THRESHOLD
        df["vol_ok"] = df["vol_ok"].fillna(False)

        return df

    # -----------------------------------------
    # 6. Displacement — vela institucional
    # -----------------------------------------
    def detectar_displacement(self, df):
        body = (df["fechamento"] - df["abertura"]).abs()
        full = df["maxima"] - df["minima"]

        df["displacement"] = (body / full) > self.DISPLACEMENT_THR
        df["displacement"] = df["displacement"].fillna(False)

        return df

    # -----------------------------------------
    # GERAR SINAIS
    # -----------------------------------------
    def gerar_sinais(self, df):
        df = df.copy()

        # etapas institucionais
        df = self.detectar_swings(df)
        df = self.detectar_bos(df)
        df = self.detectar_fvg(df)
        df = self.filtros_tendencia(df)
        df = self.filtro_volatilidade(df)
        df = self.detectar_displacement(df)

        # inicializa colunas
        df["signal_long"] = 0
        df["signal_short"] = 0
        df["sl_valor"] = np.nan
        df["tp_valor"] = np.nan
        df["trailing_valor"] = np.nan

        # ============================================================
        # 📌 LONG INSTITUCIONAL (Entrada STOP + SL estrutural)
        # ============================================================
        cond_long = (
            df["trend_up"] &
            df["bos_alta"].rolling(self.LOOKBACK_BOS).sum().gt(0) &
            df["fvg_baixa"].rolling(self.LOOKBACK_FVG).sum().gt(0) &
            df["vol_ok"] &
            df["displacement"]
        )

        df.loc[cond_long, "signal_long"] = 1
        df.loc[cond_long, "sl_valor"] = df.loc[cond_long, "swing_low"]
        df.loc[cond_long, "tp_valor"] = (
            df.loc[cond_long, "fechamento"] +
            (df.loc[cond_long, "fechamento"] - df.loc[cond_long, "swing_low"]) * self.RR_TARGET
        )
        df.loc[cond_long, "trailing_valor"] = df.loc[cond_long, "atr"] * self.TRAIL_MULT

        # ============================================================
        # 📌 SHORT INSTITUCIONAL (Entrada STOP + SL estrutural)
        # ============================================================
        cond_short = (
            df["trend_down"] &
            df["bos_baixa"].rolling(self.LOOKBACK_BOS).sum().gt(0) &
            df["fvg_alta"].rolling(self.LOOKBACK_FVG).sum().gt(0) &
            df["vol_ok"] &
            df["displacement"]
        )

        df.loc[cond_short, "signal_short"] = -1
        df.loc[cond_short, "sl_valor"] = df.loc[cond_short, "swing_high"]
        df.loc[cond_short, "tp_valor"] = (
            df.loc[cond_short, "fechamento"] -
            (df.loc[cond_short, "swing_high"] - df.loc[cond_short, "fechamento"]) * self.RR_TARGET
        )
        df.loc[cond_short, "trailing_valor"] = df.loc[cond_short, "atr"] * self.TRAIL_MULT

        return df
