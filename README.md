# Weekly Swing Confirm – Web Scanner

A professional **swing-trading scanner** for weekly trades (Buy Monday / Sell Friday) using multi-timeframe, institution-grade logic.

## Quickstart

1. Create a GitHub repo and add all files from this package.
2. Go to Streamlit Cloud (https://streamlit.io/cloud) → “New app”.
3. Connect your GitHub repo and select `streamlit_app.py`.
4. Wait for it to deploy – you'll get a public link.
5. Open the link → paste tickers (use `.NS` suffix for NSE) → click **Run Scan Now**.
6. Review candidates → press **Confirm Trade** (sends signed webhook payload).

Notes:
- Use NSE tickers with `.NS` suffix for yfinance (e.g., `RELIANCE.NS`).
- Start with paper trading. The app only sends trade intent JSON to your webhook — it does not place orders itself.
