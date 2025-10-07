import streamlit as st
from scanner.core import fetch_data, candidate_check
from scanner.scoring import score_candidate
from scanner.utils import load_tickers_from_text, load_tickers_from_csv, compute_position_size
import pandas as pd
import requests, hmac, hashlib, json, time

st.set_page_config(page_title="Weekly Swing Confirm", layout="wide")
st.title("📈 Weekly Swing Scanner + Trade Confirmation (Buy Monday / Sell Friday)")

with st.sidebar:
    st.header("🔧 Scanner Settings")
    capital = st.number_input("Capital", value=100000.0, step=1000.0)
    risk_per_trade = st.number_input("Risk per trade (fraction)", value=0.01, step=0.001)
    atr_mult = st.number_input("ATR multiplier for stop", value=1.5, step=0.1)
    min_vol_mult = st.number_input("Min relative volume", value=1.5, step=0.1)
    rsi_min = st.number_input("RSI min", value=45)
    rsi_max = st.number_input("RSI max", value=80)
    node_buffer = st.number_input("VP node avoidance buffer", value=0.02)
    max_tickers = st.number_input("Max tickers per run", value=200)

    st.markdown("---")
    st.header("🔐 Webhook Settings (for Confirm Trade)")
    webhook_url = st.text_input("Webhook URL")
    webhook_secret = st.text_input("Webhook secret")
    st.caption("Used to sign and send trade confirmation payloads (HMAC-SHA256).")

config = {
    'CAPITAL': capital,
    'RISK_PER_TRADE': risk_per_trade,
    'ATR_MULT': atr_mult,
    'MIN_VOL_MULT': min_vol_mult,
    'RSI_MIN': rsi_min,
    'RSI_MAX': rsi_max,
    'NODE_BUFFER': node_buffer
}

st.subheader("📋 Input tickers (for NSE add .NS suffix, e.g. RELIANCE.NS)")
txt = st.text_area("Paste tickers (one per line)", height=120, placeholder="RELIANCE.NS\nTCS.NS\nINFY.NS")
uploaded = st.file_uploader("Or upload CSV", type=["csv", "txt"])

if uploaded:
    tickers = load_tickers_from_csv(uploaded)
elif txt.strip():
    tickers = load_tickers_from_text(txt)
else:
    tickers = ["RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS", "ICICIBANK.NS"]

run = st.button("🚀 Run Scan Now")

if run:
    st.info(f"Running scanner on {len(tickers)} tickers...")
    results = []
    progress = st.progress(0)
    for i, t in enumerate(tickers[:int(max_tickers)], start=1):
        try:
            df = fetch_data(t)
            if df is None or len(df) < 120:
                continue
            flags = candidate_check(df, config)
            entry = flags['ticker_close']
            stop = round(entry - config['ATR_MULT'] * flags['atr'], 2)
            pos_size = compute_position_size(capital, risk_per_trade, entry, stop)
            sc = score_candidate(flags)
            results.append({
                'Ticker': t,
                'Entry': entry,
                'Stop': stop,
                'PosSize': pos_size,
                'Confidence': sc['confidence'],
                'Reasons': sc['reasons'],
                'Flags': flags
            })
        except Exception as e:
            st.warning(f"Error with {t}: {e}")
        progress.progress(int(i / len(tickers) * 100))
    progress.empty()

    if not results:
        st.warning("No trade candidates found.")
    else:
        df_display = pd.DataFrame([{
            'Ticker': r['Ticker'],
            'Entry': r['Entry'],
            'Stop': r['Stop'],
            'PosSize': r['PosSize'],
            'Confidence': r['Confidence']
        } for r in results]).sort_values(by='Confidence', ascending=False)

        st.dataframe(df_display, use_container_width=True)
        sel = st.selectbox("View details for ticker", [r['Ticker'] for r in results])
        chosen = next(r for r in results if r['Ticker'] == sel)

        st.json({
            'Reasons': chosen['Reasons'],
            'Confidence': chosen['Confidence'],
            'Flags': {k: v for k, v in chosen['Flags'].items() if not isinstance(v, pd.DataFrame)}
        })

        import plotly.graph_objects as go
        df = chosen['Flags']['df']
        fig = go.Figure()
        fig.add_trace(go.Candlestick(x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close']))
        fig.add_trace(go.Scatter(x=df.index, y=df['ema50'], name='EMA50'))
        fig.add_trace(go.Scatter(x=df.index, y=df['ema200'], name='EMA200'))
        fig.add_hline(y=chosen['Stop'], line_color='red', annotation_text='Stop')
        if chosen['Flags'].get('prev_month_high') is not None:
            fig.add_hline(y=chosen['Flags']['prev_month_high'], line_dash='dash', annotation_text='Prev Month High')
        fig.update_layout(height=600)
        st.plotly_chart(fig, use_container_width=True)

        st.markdown("### ✅ Confirm Trade")
        st.caption("Sends signed trade JSON to your webhook. No automatic order execution here.")
        if st.button("Confirm Trade"):
            if not webhook_url or not webhook_secret:
                st.error("Please set Webhook URL and secret in sidebar.")
            else:
                payload = {
                    'ticker': chosen['Ticker'],
                    'entry': chosen['Entry'],
                    'stop': chosen['Stop'],
                    'pos_size': chosen['PosSize'],
                    'confidence': chosen['Confidence'],
                    'timestamp': time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    'reasons': chosen['Reasons']
                }
                body = json.dumps(payload).encode()
                signature = hmac.new(webhook_secret.encode(), body, hashlib.sha256).hexdigest()
                headers = {'X-Signature': signature, 'Content-Type': 'application/json'}
                try:
                    resp = requests.post(webhook_url, data=body, headers=headers, timeout=10)
                    st.success(f"Webhook sent (status {resp.status_code})")
                except Exception as e:
                    st.error(f"Webhook failed: {e}")
