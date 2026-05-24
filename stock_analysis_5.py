"""Individual stock analysis: QAX, Loongson, Hygon, Rockchip, NARI"""
import baostock as bs
import pandas as pd
import numpy as np

lg = bs.login()

stocks = [
    ("sh.688561", "奇安信", "网络安全"),
    ("sh.688047", "龙芯中科", "国产CPU"),
    ("sh.688041", "海光信息", "国产GPU"),
    ("sh.603893", "瑞芯微", "AIoT芯片"),
    ("sh.600406", "国电南瑞", "电力设备"),
]

print("=" * 90)
print("INDIVIDUAL STOCK DEEP ANALYSIS")
print("=" * 90)

for code, name, sector in stocks:
    print(f"\n{'='*90}")
    print(f"  {name} ({code}) - {sector}")
    print(f"{'='*90}")

    # Get 120 days data
    rs = bs.query_history_k_data_plus(code,
        "date,open,high,low,close,volume,amount,turn,pctChg",
        start_date="2025-12-01", end_date="2026-05-19",
        frequency="d", adjustflag="3")
    data_list = []
    while (rs.error_code == "0") & rs.next():
        data_list.append(rs.get_row_data())

    if not data_list:
        print(f"  No data available for {code}")
        continue

    df = pd.DataFrame(data_list, columns=rs.fields)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date")
    for col in ["open", "high", "low", "close", "volume", "amount", "turn", "pctChg"]:
        df[col] = df[col].astype(float)

    # === Price & Returns ===
    last_close = df["close"].iloc[-1]
    ret_5d = (df["close"].iloc[-1] / df["close"].iloc[-5] - 1) * 100 if len(df) >= 5 else 0
    ret_20d = (df["close"].iloc[-1] / df["close"].iloc[-20] - 1) * 100 if len(df) >= 20 else 0
    ret_60d = (df["close"].iloc[-1] / df["close"].iloc[-60] - 1) * 100 if len(df) >= 60 else 0
    ret_120d = (df["close"].iloc[-1] / df["close"].iloc[0] - 1) * 100

    print(f"\n  Price: {last_close:.2f}")
    print(f"  Returns: 5d={ret_5d:+.2f}% | 20d={ret_20d:+.2f}% | 60d={ret_60d:+.2f}% | 120d={ret_120d:+.2f}%")

    # === Moving Averages ===
    df["MA5"] = df["close"].rolling(5).mean()
    df["MA10"] = df["close"].rolling(10).mean()
    df["MA20"] = df["close"].rolling(20).mean()
    df["MA60"] = df["close"].rolling(60).mean()

    last_ma5 = df["MA5"].iloc[-1]
    last_ma10 = df["MA10"].iloc[-1]
    last_ma20 = df["MA20"].iloc[-1]
    last_ma60 = df["MA60"].iloc[-1] if not pd.isna(df["MA60"].iloc[-1]) else None

    print(f"  MA5: {last_ma5:.2f} | MA10: {last_ma10:.2f} | MA20: {last_ma20:.2f}", end="")
    if last_ma60:
        print(f" | MA60: {last_ma60:.2f}")
    else:
        print()

    # MA trend
    if last_close > last_ma5 > last_ma10 > last_ma20:
        ma_trend = "STRONG UP (多头排列)"
    elif last_close > last_ma5 > last_ma20:
        ma_trend = "UP"
    elif last_close < last_ma5 < last_ma10 < last_ma20:
        ma_trend = "STRONG DOWN (空头排列)"
    elif last_close < last_ma5 < last_ma20:
        ma_trend = "DOWN"
    else:
        ma_trend = "SIDEWAYS"
    print(f"  MA Trend: {ma_trend}")

    # === RSI ===
    delta = df["close"].diff()
    gain = delta.where(delta > 0, 0).rolling(14).mean()
    loss_val = (-delta.where(delta < 0, 0)).rolling(14).mean()
    rs_val = gain / loss_val.replace(0, 0.001)
    df["RSI14"] = 100 - (100 / (1 + rs_val))
    last_rsi = df["RSI14"].iloc[-1]

    # RSI6
    gain6 = delta.where(delta > 0, 0).rolling(6).mean()
    loss6 = (-delta.where(delta < 0, 0)).rolling(6).mean()
    rs6 = gain6 / loss6.replace(0, 0.001)
    df["RSI6"] = 100 - (100 / (1 + rs6))
    last_rsi6 = df["RSI6"].iloc[-1]

    rsi_signal = "EXTREME OB" if last_rsi > 85 else "OVERBOUGHT" if last_rsi > 70 else "OVERSOLD" if last_rsi < 30 else "EXTREME OS" if last_rsi < 15 else "NEUTRAL"
    print(f"  RSI6: {last_rsi6:.1f} | RSI14: {last_rsi:.1f} ({rsi_signal})")

    # === MACD ===
    df["EMA12"] = df["close"].ewm(span=12).mean()
    df["EMA26"] = df["close"].ewm(span=26).mean()
    df["DIF"] = df["EMA12"] - df["EMA26"]
    df["DEA"] = df["DIF"].ewm(span=9).mean()
    df["MACD"] = (df["DIF"] - df["DEA"]) * 2

    last_dif = df["DIF"].iloc[-1]
    last_dea = df["DEA"].iloc[-1]
    last_macd = df["MACD"].iloc[-1]
    prev_dif = df["DIF"].iloc[-2]
    prev_dea = df["DEA"].iloc[-2]

    if last_dif > last_dea and prev_dif <= prev_dea:
        macd_signal = "GOLDEN CROSS (金叉)"
    elif last_dif < last_dea and prev_dif >= prev_dea:
        macd_signal = "DEAD CROSS (死叉)"
    elif last_dif > last_dea and last_macd > 0:
        macd_signal = "BULLISH (多头)"
    elif last_dif > last_dea and last_macd < 0:
        macd_signal = "WEAKENING (多头减弱)"
    elif last_dif < last_dea and last_macd < 0:
        macd_signal = "BEARISH (空头)"
    else:
        macd_signal = "RECOVERING (空头减弱)"
    print(f"  MACD: DIF={last_dif:.2f} DEA={last_dea:.2f} MACD={last_macd:.4f} → {macd_signal}")

    # === Bollinger Bands ===
    df["BB_mid"] = df["close"].rolling(20).mean()
    df["BB_std"] = df["close"].rolling(20).std()
    df["BB_upper"] = df["BB_mid"] + 2 * df["BB_std"]
    df["BB_lower"] = df["BB_mid"] - 2 * df["BB_std"]
    bb_pos = (last_close - df["BB_lower"].iloc[-1]) / (df["BB_upper"].iloc[-1] - df["BB_lower"].iloc[-1]) * 100
    print(f"  Bollinger: {bb_pos:.0f}% (0%=lower, 100%=upper)")

    # === Volume Analysis ===
    vol_5d = df["volume"].tail(5).mean()
    vol_20d = df["volume"].tail(20).mean()
    vol_ratio = vol_5d / vol_20d if vol_20d > 0 else 1
    vol_signal = "SURGE" if vol_ratio > 1.5 else "UP" if vol_ratio > 1.2 else "SHRINK" if vol_ratio < 0.8 else "NORMAL"
    print(f"  Volume 5d/20d: {vol_ratio:.2f} ({vol_signal})")

    # === Capital Flow ===
    df["inflow"] = df.apply(lambda r: r["amount"] if r["pctChg"] > 0 else 0, axis=1)
    df["outflow"] = df.apply(lambda r: r["amount"] if r["pctChg"] < 0 else 0, axis=1)
    net_5d = (df["inflow"].tail(5).sum() - df["outflow"].tail(5).sum()) / 1e8
    net_20d = (df["inflow"].tail(20).sum() - df["outflow"].tail(20).sum()) / 1e8
    total_5d = (df["inflow"].tail(5).sum() + df["outflow"].tail(5).sum()) / 1e8
    net_ratio_5d = (net_5d / total_5d * 100) if total_5d > 0 else 0
    flow_signal = "STRONG INFLOW" if net_ratio_5d > 20 else "INFLOW" if net_ratio_5d > 5 else "STRONG OUTFLOW" if net_ratio_5d < -20 else "OUTFLOW" if net_ratio_5d < -5 else "NEUTRAL"
    print(f"  Capital Flow 5d: {net_5d:+.2f}亿 ({net_ratio_5d:+.1f}%) → {flow_signal}")
    print(f"  Capital Flow 20d: {net_20d:+.2f}亿")

    # === Support/Resistance ===
    recent_high = df["high"].tail(20).max()
    recent_low = df["low"].tail(20).min()
    print(f"  20d High: {recent_high:.2f} | 20d Low: {recent_low:.2f}")

    # === Recent 10 days detail ===
    print(f"\n  Recent 10 days:")
    print(f"  {'Date':<12} {'Close':>8} {'Chg%':>7} {'Vol(万)':>10} {'Amount(亿)':>10} {'RSI14':>6}")
    recent = df.tail(10)
    for _, row in recent.iterrows():
        rsi = row.get("RSI14", 0)
        print(f"  {row['date'].strftime('%Y-%m-%d'):<12} {row['close']:>8.2f} {row['pctChg']:>+6.2f}% {row['volume']/1e4:>10.0f} {row['amount']/1e8:>10.2f} {rsi:>6.1f}")

    # === Comprehensive Assessment ===
    print(f"\n  --- COMPREHENSIVE ASSESSMENT ---")

    # Score components
    scores = {}

    # Trend score (0-100)
    if ma_trend == "STRONG UP": scores["trend"] = 90
    elif ma_trend == "UP": scores["trend"] = 70
    elif ma_trend == "SIDEWAYS": scores["trend"] = 50
    elif ma_trend == "DOWN": scores["trend"] = 30
    else: scores["trend"] = 10

    # Momentum score (0-100)
    if ret_5d > 10: scores["momentum"] = 90
    elif ret_5d > 5: scores["momentum"] = 75
    elif ret_5d > 0: scores["momentum"] = 60
    elif ret_5d > -5: scores["momentum"] = 40
    else: scores["momentum"] = 20

    # RSI score (0-100, 50 is neutral)
    if 40 <= last_rsi <= 60: scores["rsi"] = 80
    elif 30 <= last_rsi <= 70: scores["rsi"] = 60
    elif 20 <= last_rsi <= 80: scores["rsi"] = 40
    else: scores["rsi"] = 20

    # Capital flow score (0-100)
    if net_ratio_5d > 30: scores["flow"] = 90
    elif net_ratio_5d > 10: scores["flow"] = 75
    elif net_ratio_5d > 0: scores["flow"] = 60
    elif net_ratio_5d > -10: scores["flow"] = 40
    else: scores["flow"] = 20

    # MACD score (0-100)
    if "GOLDEN" in macd_signal or "BULLISH" in macd_signal: scores["macd"] = 80
    elif "WEAKENING" in macd_signal or "RECOVERING" in macd_signal: scores["macd"] = 50
    else: scores["macd"] = 20

    total_score = sum(scores.values()) / len(scores)

    print(f"  Trend: {scores['trend']}/100 | Momentum: {scores['momentum']}/100 | RSI: {scores['rsi']}/100")
    print(f"  Flow: {scores['flow']}/100 | MACD: {scores['macd']}/100")
    print(f"  TOTAL SCORE: {total_score:.0f}/100")

    if total_score >= 75:
        action = "BUY - 多项指标看多"
    elif total_score >= 60:
        action = "HOLD/BUY - 偏多，可持有或轻仓买入"
    elif total_score >= 45:
        action = "HOLD - 中性，观望为主"
    elif total_score >= 30:
        action = "REDUCE - 偏空，建议减仓"
    else:
        action = "SELL - 多项指标看空"

    print(f"  ACTION: {action}")

    # Risk warnings
    risks = []
    if last_rsi > 80: risks.append(f"RSI{last_rsi:.0f}极度超买，回调风险大")
    elif last_rsi > 70: risks.append(f"RSI{last_rsi:.0f}超买，注意回调")
    if last_rsi < 30: risks.append(f"RSI{last_rsi:.0f}超卖，可能反弹")
    if "DEAD" in macd_signal: risks.append("MACD死叉，中期看空")
    if net_ratio_5d < -20: risks.append("资金大幅流出")
    if ret_5d > 15: risks.append("5日涨幅过大，获利盘多")
    if ret_5d < -10: risks.append("5日跌幅过大，可能有止损盘")
    if vol_ratio > 1.5 and ret_5d < 0: risks.append("放量下跌，主力出货")
    if vol_ratio < 0.7: risks.append("缩量，市场关注度低")

    if risks:
        print(f"  RISKS:")
        for r in risks:
            print(f"    ⚠️ {r}")

bs.logout()

# === Comparison Summary ===
print(f"\n{'='*90}")
print(f"COMPARISON SUMMARY")
print(f"{'='*90}")
