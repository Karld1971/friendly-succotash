import time, pytz
import pandas as pd
from datetime import datetime, timedelta
import ccxt

def ema(series, span):
    return series.ewm(span=span, adjust=False).mean()

def sma(series, window):
    return series.rolling(window=window, min_periods=window).mean()

def compute_ma(df, fast, slow, use_ema=True):
    if use_ema:
        df['fast'] = ema(df['close'], fast)
        df['slow'] = ema(df['close'], slow)
    else:
        df['fast'] = sma(df['close'], fast)
        df['slow'] = sma(df['close'], slow)
    return df

def find_crosses(df):
    cond_prev = (df['fast'].shift(1) <= df['slow'].shift(1))
    cond_now  = (df['fast'] > df['slow'])
    return df.index[cond_prev & cond_now]

def max_runup_before_reversal(df, start_ix, reversal_dd=0.02):
    peak_price = df.loc[start_ix, 'close']
    peak_ix = start_ix
    reverse_reason = None
    idx_list = list(df.index)
    start_pos = idx_list.index(start_ix)
    for ix in df.index[start_pos+1:]:
        c = df.loc[ix, 'close']
        if c > peak_price:
            peak_price = c
            peak_ix = ix
        if df.loc[ix, 'fast'] < df.loc[ix, 'slow']:
            reverse_reason = 'bear_cross'
            break
        dd = (peak_price - c) / peak_price
        if dd >= reversal_dd:
            reverse_reason = 'drawdown'
            break
    runup = (peak_price - df.loc[start_ix, 'close']) / df.loc[start_ix, 'close']
    return float(round(runup, 6)), peak_ix, (reverse_reason or 'end_of_data')

def scan_yesterday(timeframe="4h", fast=13, slow=36, use_ema=True, reversal_dd_pct=2.0, tz_str="Australia/Perth", since_days=60, ex_name="binance"):
    tz = pytz.timezone(tz_str)
    now_tz = datetime.now(tz)
    yesterday_date = (now_tz - timedelta(days=1)).date()

    # Exchange
    if ex_name == "binanceusdm":
        ex = ccxt.binanceusdm({"enableRateLimit": True, "options": {"adjustForTimeDifference": True}})
    else:
        ex = ccxt.binance({"enableRateLimit": True, "options": {"adjustForTimeDifference": True}})

    markets = ex.load_markets()
    if ex_name == "binanceusdm":
        symbols = sorted([s for s in markets if s.endswith(":USDT")])
    else:
        symbols = sorted([s for s in markets if s.endswith("/USDT") and markets[s].get('spot')])

    since_ms = int((datetime.utcnow() - timedelta(days=since_days)).timestamp() * 1000)
    reversal_dd = float(reversal_dd_pct)/100.0

    yrows = []
    allrows = []

    for sym in symbols:
        try:
            ohlcv = ex.fetch_ohlcv(sym, timeframe=timeframe, since=since_ms, limit=1500)
            if not ohlcv or len(ohlcv) < max(fast, slow) + 5:
                continue
            import pandas as pd
            df = pd.DataFrame(ohlcv, columns=["timestamp","open","high","low","close","volume"])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms', utc=True)
            df = df.set_index('timestamp')
            df = compute_ma(df, int(fast), int(slow), use_ema=use_ema)
            crosses_ix = find_crosses(df)

            idx_list = list(df.index)
            for ix in crosses_ix:
                cross_time_local = ix.tz_convert(tz)
                row = {
                    "symbol": sym,
                    "cross_time": cross_time_local.isoformat(),
                    "price_at_cross": float(df.loc[ix, 'close']),
                    "timeframe": timeframe,
                    "fast": int(fast),
                    "slow": int(slow),
                    "ema": bool(use_ema),
                }
                allrows.append(row.copy())
                pos = idx_list.index(ix)
                if pos+1 >= len(idx_list):
                    continue
                start_ix = idx_list[pos+1]
                runup, peak_ix, reason = max_runup_before_reversal(df, start_ix, reversal_dd)
                row.update({
                    "max_runup_pct": round(runup*100.0, 3),
                    "peak_time": peak_ix.tz_convert(tz).isoformat(),
                    "reverse_reason": reason,
                    "bars_to_peak": (idx_list.index(peak_ix) - pos),
                })
                if cross_time_local.date() == yesterday_date:
                    yrows.append(row)
        except ccxt.NetworkError:
            time.sleep(0.25)
            continue
        except Exception:
            continue

    import pandas as pd
    df_all = pd.DataFrame(allrows)
    df_yday = pd.DataFrame(yrows).sort_values("max_runup_pct", ascending=False)
    return df_yday, df_all
