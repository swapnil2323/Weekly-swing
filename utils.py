import pandas as pd

def load_tickers_from_text(txt):
    return [x.strip() for x in txt.splitlines() if x.strip()]

def load_tickers_from_csv(uploaded_file):
    try:
        df = pd.read_csv(uploaded_file, header=None)
        return df[0].astype(str).tolist()
    except Exception:
        try:
            s = uploaded_file.getvalue().decode('utf-8')
            return [x.strip() for x in s.splitlines() if x.strip()]
        except Exception:
            return []

def compute_position_size(capital, risk_per_trade, entry, stop):
    if entry <= stop or stop is None:
        return 0
    per_share = entry - stop
    risk_amt = capital * risk_per_trade
    return int(risk_amt / per_share)
