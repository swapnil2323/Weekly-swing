import yfinance as yf
import pandas as pd
import numpy as np
from ta.trend import EMAIndicator, MACD
from ta.momentum import RSIIndicator
from ta.volatility import AverageTrueRange

def fetch_data(ticker, period_days=800):
    df = yf.download(ticker, period=f"{period_days}d", interval="1d", progress=False)
    if df is None or df.empty:
        return None
    df.index = pd.to_datetime(df.index)
    return df

def add_indicators(df):
    df = df.copy()
    df['ema50'] = EMAIndicator(df['Close'], 50).ema_indicator()
    df['ema200'] = EMAIndicator(df['Close'], 200).ema_indicator()
    macd = MACD(df['Close'])
    df['macd'] = macd.macd()
    df['macd_sig'] = macd.macd_signal()
    df['rsi'] = RSIIndicator(df['Close']).rsi()
    df['atr'] = AverageTrueRange(df['High'], df['Low'], df['Close']).average_true_range()
    return df

def monthly_high_low(df):
    monthly = df.resample('M').agg({'High': 'max', 'Low': 'min', 'Close': 'last'})
    return monthly

def simple_volume_profile_node(df, bins=30):
    vals = np.linspace(df['Low'].min(), df['High'].max(), bins+1)
    vol_hist = np.zeros(bins)
    for _, row in df.iterrows():
        low, high, vol = row['Low'], row['High'], row['Volume']
        if high==low:
            i = np.searchsorted(vals, low) - 1
            if 0 <= i < bins:
                vol_hist[i] += vol
            continue
        mask = (vals[:-1] < high) & (vals[1:] > low)
        for i in np.where(mask)[0]:
            bin_low, bin_high = vals[i], vals[i+1]
            overlap = min(bin_high, high) - max(bin_low, low)
            if overlap>0:
                vol_hist[i] += vol * (overlap / (high - low))
    node_idx = vol_hist.argmax()
    node_price = (vals[node_idx] + vals[node_idx+1]) / 2
    return node_price

def candidate_check(df, config):
    df = add_indicators(df)
    last = df.iloc[-1]
    mh = monthly_high_low(df)
    prev_high = mh.iloc[-2]['High'] if len(mh) >= 2 else None
    node_price = simple_volume_profile_node(df.tail(60))
    flags = {
        'ticker_close': float(last['Close']),
        'prev_month_high': float(prev_high) if prev_high is not None else None,
        'trend_ok': bool(last['Close'] > last['ema50'] and last['Close'] > last['ema200']),
        'monthly_breakout': bool(prev_high is not None and last['Close'] > prev_high),
        'vol_ok': bool(last['Volume'] > df['Volume'].mean() * config['MIN_VOL_MULT']),
        'rsi_ok': bool(config['RSI_MIN'] < last['rsi'] < config['RSI_MAX']),
        'macd_ok': bool(last['macd'] > last['macd_sig']),
        'node_ok': bool(abs(node_price - last['Close']) / last['Close'] > config['NODE_BUFFER']),
        'atr': float(last['atr']),
        'df': df
    }
    return flags
