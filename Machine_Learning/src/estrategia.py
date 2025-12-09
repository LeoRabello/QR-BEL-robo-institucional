import pandas as pd
import numpy as np

class EstrategiaTendenciaV2:
    def __init__(self, 
                 ema_curta=8, ema_longa=20, ema_macro=100,
                 rsi_periodo=8, rsi_lim_compra=55, rsi_lim_venda=45,
                 atr_periodo=10, atr_min_pct=0.15, rompimento_lookback=4,
                 sl_atr=1.0, tp_atr=2.0, trailing_atr=0.5,
                 debug=False):

        # Parâmetros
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

    # ------------------------------
    # SAFE GET — garante Series
    # ------------------------------
    def safe_col(self, df, col):
        s = df.get(col)
        if s is None or isinstance(s, (int, float, bool)):
            return pd.Series(0, index=df.index)
        return s.fillna(0)

    # ------------------------------
    # EMAs (mais rápidas e estáveis)
    # ------------------------------
    def calcular_emas(self, df):
        f = df['fechamento']
        df['ema_curta'] = f.ewm(span=self.ema_curta, adjust=False).mean()
        df['ema_longa'] = f.ewm(span=self.ema_longa, adjust=False).mean()
        df['ema_macro'] = f.ewm(span=self.ema_macro, adjust=False).mean()
        return df

    # ------------------------------
    # RSI otimizado / mais estável
    # ------------------------------
    def calcular_rsi(self, df):
        delta = df['fechamento'].diff()

        ganho = delta.clip(lower=0)
        perda = (-delta).clip(lower=0)

        media_ganho = ganho.ewm(alpha=1/self.rsi_periodo, adjust=False).mean()
        media_perda = perda.ewm(alpha=1/self.rsi_periodo, adjust=False).mean()

        rs = media_ganho / media_perda
        df['rsi'] = 100 - (100 / (1 + rs))
        df['rsi'] = df['rsi'].fillna(50)

        return df

    # ------------------------------
    # ATR (corrigido, rápido e robusto)
    # ------------------------------
    def calcular_atr(self, df):

        close_shift = df['fechamento'].shift(1).fillna(df['fechamento'])

        tr1 = df['maxima'] - df['minima']
        tr2 = (df['maxima'] - close_shift).abs()
        tr3 = (df['minima'] - close_shift).abs()

        df['tr'] = np.maximum.reduce([tr1, tr2, tr3])

        atr = df['tr'].rolling(self.atr_periodo).mean()
        df['atr_pct'] = (atr / df['fechamento']).replace([np.inf, -np.inf], 0).fillna(0)

        # Normalização mínima
        min_pct = self.atr_min_pct / 100
        df['atr_pct_normalizada'] = df['atr_pct'].clip(lower=min_pct)

        df['atr_ok'] = df['atr_pct'] > min_pct

        return df

    # ------------------------------
    # Candle patterns
    # ------------------------------
    def detectar_candles(self, df):

        martelo       = self.safe_col(df, 'martelo')
        eng_alta      = self.safe_col(df, 'engolfo_alta')
        estrela_m     = self.safe_col(df, 'estrela_manha')
        pin_alta      = self.safe_col(df, 'pinbar_alta')

        mart_inv      = self.safe_col(df, 'martelo_invertido')
        eng_baixa     = self.safe_col(df, 'engolfo_baixa')
        estrela_t     = self.safe_col(df, 'estrela_tarde')
        pin_baixa     = self.safe_col(df, 'pinbar_baixa')

        df['candle_alta'] = (
            (martelo == 1) |
            (eng_alta == 1) |
            (estrela_m == 1) |
            (pin_alta == 1)
        )

        df['candle_baixa'] = (
            (mart_inv == 1) |
            (eng_baixa == 1) |
            (estrela_t == 1) |
            (pin_baixa == 1)
        )

        return df

    # ------------------------------
    # Sinais
    # ------------------------------
    def gerar_sinais(self, df):

        df[['fechamento', 'maxima', 'minima']] = df[['fechamento', 'maxima', 'minima']].astype(float)

        df = self.calcular_emas(df)
        df = self.calcular_rsi(df)
        df = self.calcular_atr(df)
        df = self.detectar_candles(df)

        ema_up   = df['ema_curta'] > df['ema_longa']
        ema_down = df['ema_curta'] < df['ema_longa']

        acima = df['fechamento'] > df['ema_macro']
        abaixo = df['fechamento'] < df['ema_macro']

        tendencia_compra = ema_up & acima
        tendencia_venda  = ema_down & abaixo

        rsi_compra = df['rsi'] > self.rsi_lim_compra
        rsi_venda  = df['rsi'] < self.rsi_lim_venda

        max_lb = df['maxima'].rolling(self.rompimento_lookback).max().shift(1)
        min_lb = df['minima'].rolling(self.rompimento_lookback).min().shift(1)

        romp_compra = df['fechamento'] > max_lb
        romp_venda  = df['fechamento'] < min_lb

        cond_long  = tendencia_compra & romp_compra
        cond_short = tendencia_venda & romp_venda

        df['signal_long'] = (
            cond_long &
            df['atr_ok'] &
            (rsi_compra | df['candle_alta'])
        ).astype(int)

        df['signal_short'] = -(
            cond_short &
            df['atr_ok'] &
            (rsi_venda | df['candle_baixa'])
        ).astype(int)

        # Evita sinais duplicados
        df['signal_long']  = df['signal_long'] & (~df['signal_long'].shift(1).fillna(0).astype(bool))
        df['signal_short'] = df['signal_short'] & (~df['signal_short'].shift(1).fillna(0).astype(bool))

        # SL / TP / Trailing
        atr_norm = df['atr_pct_normalizada'] * df['fechamento']

        df['sl_valor'] = df['fechamento'] - self.sl_atr * atr_norm
        df['tp_valor'] = df['fechamento'] + self.tp_atr * atr_norm
        df['trailing_valor'] = self.trailing_atr * atr_norm

        if self.debug:
            print(df.tail(10))

        return df
