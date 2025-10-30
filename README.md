# Binance Golden Cross Scanner (Gradio App)

A phone-friendly web app that scans **Binance USDT pairs** for **golden crosses that occurred yesterday** and reports the **max % run-up before first reversal**.

**Defaults**
- Timeframe: 4h
- MAs: EMA 13/36 (toggle to SMA 50/200)
- Market: Spot (USDT). Can switch to Futures (USDT-M)
- Timezone: Australia/Perth
- Reversal rule: until bear re-cross or drawdown X% (default 2%)

## Run locally
```bash
pip install -r requirements.txt
python app.py
```

## Deploy on Hugging Face Spaces
- Space type: **Gradio**
- Runtime: Python 3.10+
- Files needed: `app.py`, `golden_cross_scan.py`, `requirements.txt`
