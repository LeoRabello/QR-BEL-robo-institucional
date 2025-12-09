import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime

def connect():
    if not mt5.initialize():
        raise RuntimeError("Erro ao conectar ao MetaTrader 5")
    print("MT5 conectado com sucesso!")

def get_data(symbol="XAUUSD", timeframe=mt5.TIMEFRAME_M30, num_bars=5000):
    """
    Puxa dados do MetaTrader e retorna um DataFrame organizado.
    """
    rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, num_bars)
    if rates is None:
        raise RuntimeError("Erro ao obter dados do MT5")

    df = pd.DataFrame(rates)
    df['time'] = pd.to_datetime(df['time'], unit='s')

    df.rename(columns={
        "time": "datetime",
        "open": "open",
        "high": "high",
        "low": "low",
        "close": "close",
        "tick_volume": "volume"
    }, inplace=True)

    return df[['datetime', 'open', 'high', 'low', 'close', 'volume']]

def save_csv(df, filename="../data/raw/XAUUSD_M30.csv"):
    df.to_csv(filename, index=False)
    print(f"Arquivo salvo em: {filename}")

if __name__ == "__main__":
    connect()
    df = get_data()
    save_csv(df)
