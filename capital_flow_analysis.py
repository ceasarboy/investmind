"""Capital flow analysis with longer history"""
import baostock as bs
import pandas as pd
import numpy as np

lg = bs.login()

stocks = [
    ("sh.600000", "浦发银行", "AI"), ("sh.601800", "中国交建", "AI"),
    ("sz.000877", "天山股份", "AI"), ("sh.601186", "中国铁建", "AI"),
    ("sh.600373", "中文传媒", "AI"), ("sh.600997", "开滦股份", "AI"),
    ("sh.601686", "友发集团", "AI"), ("sh.601166", "兴业银行", "AI"),
    ("sz.002050", "三花智控", "USER"), ("sz.002938", "鹏鼎控股", "USER"),
    ("sh.600584", "长电科技", "USER"), ("sh.688820", "盛合晶微", "USER"),
    ("sh.688212", "澳华内镜", "USER"), ("sz.003031", "中瓷电子", "USER"),
    ("sh.600941", "中国移动", "USER"), ("sh.600406", "国电南瑞", "USER"),
]

ai_codes = {"sh.600000","sh.601800","sz.000877","sh.601186","sh.600373","sh.600997","sh.601686","sh.601166"}

print("=" * 80)
print("CAPITAL FLOW ANALYSIS (60 Days History)")
print("=" * 80)

results = []
for code, name, label in stocks:
    rs = bs.query_history_k_data_plus(code,
        "date,close,high,low,volume,amount,turn,pctChg",
        start_date="2026-03-01", end_date="2026-05-19",
        frequency="d", adjustflag="3")
    data_list = []
    while (rs.error_code == "0") & rs.next():
        data_list.append(rs.get_row_data())
    if data_list:
        df = pd.DataFrame(data_list, columns=rs.fields)
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date")
        df["close"] = df["close"].astype(float)
        df["volume"] = df["volume"].astype(float)
        df["amount"] = df["amount"].astype(float)
        df["turn"] = df["turn"].astype(float)
        df["pctChg"] = df["pctChg"].astype(float)

        # Capital flow proxy: amount * direction
        # Up day amount = inflow, Down day amount = outflow
        df["inflow"] = df.apply(lambda r: r["amount"] if r["pctChg"] > 0 else 0, axis=1)
        df["outflow"] = df.apply(lambda r: r["amount"] if r["pctChg"] < 0 else 0, axis=1)

        # 5d / 20d / 60d aggregates
        inflow_5d = df["inflow"].tail(5).sum() / 1e8
        outflow_5d = df["outflow"].tail(5).sum() / 1e8
        net_5d = inflow_5d - outflow_5d

        inflow_20d = df["inflow"].tail(20).sum() / 1e8
        outflow_20d = df["outflow"].tail(20).sum() / 1e8
        net_20d = inflow_20d - outflow_20d

        # RSI14
        delta = df["close"].diff()
        gain = delta.where(delta > 0, 0).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs_val = gain / loss.replace(0, 0.001)
        df["RSI14"] = 100 - (100 / (1 + rs_val))
        last_rsi = df["RSI14"].iloc[-1]

        # MA trend
        df["MA5"] = df["close"].rolling(5).mean()
        df["MA20"] = df["close"].rolling(20).mean()

        # Volume ratio
        vol_5d = df["volume"].tail(5).mean()
        vol_20d = df["volume"].tail(20).mean()
        vol_ratio = vol_5d / vol_20d if vol_20d > 0 else 1

        # Price momentum
        ret_5d = (df["close"].iloc[-1] / df["close"].iloc[-5] - 1) * 100 if len(df) >= 5 else 0
        ret_20d = (df["close"].iloc[-1] / df["close"].iloc[-20] - 1) * 100 if len(df) >= 20 else 0

        # Net flow ratio (5d)
        total_5d = inflow_5d + outflow_5d
        net_ratio_5d = (net_5d / total_5d * 100) if total_5d > 0 else 0

        # Net flow ratio (20d)
        total_20d = inflow_20d + outflow_20d
        net_ratio_20d = (net_20d / total_20d * 100) if total_20d > 0 else 0

        portfolio = "AI" if code in ai_codes else "User"

        results.append({
            "name": name, "portfolio": portfolio,
            "net_5d": net_5d, "net_20d": net_20d,
            "net_ratio_5d": net_ratio_5d, "net_ratio_20d": net_ratio_20d,
            "rsi": last_rsi, "vol_ratio": vol_ratio,
            "ret_5d": ret_5d, "ret_20d": ret_20d,
            "inflow_5d": inflow_5d, "outflow_5d": outflow_5d,
        })

# Print results
print(f"\n{'Stock':<10} {'Portfolio':>4} {'5d NetFlow':>12} {'5d Ratio':>10} {'20d NetFlow':>12} {'20d Ratio':>10} {'RSI14':>6} {'VolR':>6} {'5d Ret':>8} {'20d Ret':>8}")
print("-" * 100)

for r in sorted(results, key=lambda x: x["net_ratio_5d"], reverse=True):
    print(f"{r['name']:<10} {r['portfolio']:>4} {r['net_5d']:>+10.2f}亿 {r['net_ratio_5d']:>+8.1f}% {r['net_20d']:>+10.2f}亿 {r['net_ratio_20d']:>+8.1f}% {r['rsi']:>6.1f} {r['vol_ratio']:>5.2f} {r['ret_5d']:>+7.2f}% {r['ret_20d']:>+7.2f}%")

# Signal summary
print(f"\n{'='*80}")
print("SIGNAL SUMMARY")
print("=" * 80)

for r in sorted(results, key=lambda x: x["net_ratio_5d"], reverse=True):
    signals = []
    if r["net_ratio_5d"] > 20:
        signals.append("STRONG INFLOW")
    elif r["net_ratio_5d"] > 5:
        signals.append("INFLOW")
    elif r["net_ratio_5d"] < -20:
        signals.append("STRONG OUTFLOW")
    elif r["net_ratio_5d"] < -5:
        signals.append("OUTFLOW")

    if r["rsi"] > 70:
        signals.append("OVERBOUGHT")
    elif r["rsi"] < 30:
        signals.append("OVERSOLD")

    if r["vol_ratio"] > 1.5:
        signals.append("VOL SURGE")
    elif r["vol_ratio"] > 1.2:
        signals.append("VOL UP")

    if r["ret_5d"] > 10:
        signals.append("HOT")
    elif r["ret_5d"] < -5:
        signals.append("WEAK")

    signal_str = " | ".join(signals) if signals else "NEUTRAL"
    print(f"  {r['name']:<10} [{r['portfolio']:>4}] {signal_str}")

# Market risk assessment
print(f"\n{'='*80}")
print("MARKET RISK ASSESSMENT")
print("=" * 80)

# Get index data for risk
rs = bs.query_history_k_data_plus("sh.000001",
    "date,close,pctChg",
    start_date="2026-03-01", end_date="2026-05-19",
    frequency="d", adjustflag="3")
idx_data = []
while (rs.error_code == "0") & rs.next():
    idx_data.append(rs.get_row_data())
if idx_data:
    df_idx = pd.DataFrame(idx_data, columns=rs.fields)
    df_idx["date"] = pd.to_datetime(df_idx["date"])
    df_idx = df_idx.sort_values("date")
    df_idx["close"] = df_idx["close"].astype(float)
    df_idx["pctChg"] = df_idx["pctChg"].astype(float)

    # Volatility
    df_idx["MA20"] = df_idx["close"].rolling(20).mean()
    df_idx["MA60"] = df_idx["close"].rolling(60).mean()
    last_close = df_idx["close"].iloc[-1]
    last_ma20 = df_idx["MA20"].iloc[-1]
    last_ma60 = df_idx["MA60"].iloc[-1] if not pd.isna(df_idx["MA60"].iloc[-1]) else last_ma20

    # Recent volatility (20d std of daily returns)
    vol_20d = df_idx["pctChg"].tail(20).std()

    # Max drawdown in recent 20 days
    recent = df_idx.tail(20)
    peak = recent["close"].cummax()
    drawdown = ((recent["close"] - peak) / peak).min() * 100

    print(f"\n  上证指数 Risk Metrics:")
    print(f"    Current: {last_close:.2f}")
    print(f"    MA20: {last_ma20:.2f} ({'ABOVE' if last_close > last_ma20 else 'BELOW'})")
    print(f"    MA60: {last_ma60:.2f} ({'ABOVE' if last_close > last_ma60 else 'BELOW'})")
    print(f"    20d Volatility: {vol_20d:.2f}%")
    print(f"    20d Max Drawdown: {drawdown:.2f}%")

    if last_close > last_ma20 > last_ma60:
        market_trend = "BULL TREND"
    elif last_close < last_ma20 < last_ma60:
        market_trend = "BEAR TREND"
    elif last_close < last_ma20:
        market_trend = "CORRECTION"
    else:
        market_trend = "RECOVERY"

    print(f"    Market Trend: {market_trend}")

    if market_trend == "BEAR TREND":
        print(f"\n    WARNING: 大势看空，建议减仓或空仓！")
    elif market_trend == "CORRECTION":
        print(f"\n    CAUTION: 市场回调中，谨慎操作，避免追高。")
    elif market_trend == "RECOVERY":
        print(f"\n    OK: 市场企稳回升，可适度加仓。")
    else:
        print(f"\n    GOOD: 牛市趋势，可积极操作。")

bs.logout()
