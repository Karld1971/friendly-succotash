import gradio as gr
import pandas as pd
from golden_cross_scan import scan_yesterday

def run_scan(timeframe, ma_style, fast, slow, reversal_dd_pct, tz_str, market_type):
    use_ema = (ma_style == "EMA")
    ex_name = "binanceusdm" if market_type == "Futures (USDT-M)" else "binance"
    df_yday, df_all = scan_yesterday(
        timeframe=timeframe,
        fast=int(fast),
        slow=int(slow),
        use_ema=use_ema,
        reversal_dd_pct=float(reversal_dd_pct),
        tz_str=tz_str,
        since_days=60,
        ex_name=ex_name
    )
    # Save CSVs for download
    df_yday.to_csv("results_yesterday.csv", index=False)
    df_all.to_csv("crosses_all.csv", index=False)

    if df_yday.empty:
        summary = "No crosses found yesterday with current settings."
    else:
        # show top 10
        top = df_yday.head(10)[["symbol","max_runup_pct"]]
        summary = f"Found {len(df_yday)} crosses yesterday. Top 10 by run-up:\n{top.to_string(index=False)}"
    return summary, df_yday, "results_yesterday.csv", "crosses_all.csv"

with gr.Blocks(title="Binance Golden Cross Scanner") as demo:
    gr.Markdown("## 📈 Binance Golden Cross Scanner (Yesterday)")
    with gr.Row():
        timeframe = gr.Dropdown(choices=["15m","30m","1h","2h","4h","6h","12h","1d"], value="4h", label="Timeframe")
        ma_style = gr.Radio(choices=["EMA","SMA"], value="EMA", label="MA Type")
        fast = gr.Number(value=13, label="Fast length", precision=0)
        slow = gr.Number(value=36, label="Slow length", precision=0)
    with gr.Row():
        reversal_dd_pct = gr.Number(value=2.0, label="Reversal drawdown %", precision=2)
        tz_str = gr.Textbox(value="Australia/Perth", label="Timezone (IANA)")
        market_type = gr.Radio(choices=["Spot (USDT)","Futures (USDT-M)"], value="Spot (USDT)", label="Market")

    run_btn = gr.Button("🔎 Scan Yesterday")
    summary = gr.Textbox(label="Summary", lines=4)
    df_out = gr.Dataframe(label="Results (Yesterday)", interactive=False)
    yday_file = gr.File(label="Download results_yesterday.csv")
    all_file = gr.File(label="Download crosses_all.csv")

    run_btn.click(
        fn=run_scan,
        inputs=[timeframe, ma_style, fast, slow, reversal_dd_pct, tz_str, market_type],
        outputs=[summary, df_out, yday_file, all_file]
    )

# HF Spaces will call demo.launch() automatically if named `demo`
if __name__ == "__main__":
    demo.launch()
