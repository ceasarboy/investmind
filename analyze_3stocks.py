"""Analyze Yunnan Germanium, Tatfoong, Accelink"""
import baostock as bs
import pandas as pd
import numpy as np

lg = bs.login()

stocks = [
    ("sz.002428", "云南锗业", "锗材料/光通信"),
    ("sh.600330", "天通股份", "蓝宝石/压电晶体"),
    ("sz.002281", "光迅科技", "光模块/光通信"),
]

for code, name, sector in stocks:
    print(f"\n{'='*90}")
    print(f"  {name} ({code}) - {sector}")
    print(f"{'='*90}")

    rs = bs.query_history_k_data_plus(code,
        "date,open,high,low,close,volume,amount,pctChg,turn",
        start_date="2026-03-20", end_date="2026-05-23",
        frequency="d", adjustflag="3")
    data = []
    while (rs.error_code == "0") & rs.next():
        data.append(rs.get_row_data())

    if not data:
        print(f"  No data for {code}")
        continue

    df = pd.DataFrame(data_list := data, columns=rs.fields)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date")
    for col in ["open", "high", "low", "close", "volume", "amount", "pctChg", "turn"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    last_close = df["close"].iloc[-1]

    # Returns
    ret_5d = (df["close"].iloc[-1] / df["close"].iloc[-5] - 1) * 100
    ret_10d = (df["close"].iloc[-1] / df["close"].iloc[-10] - 1) * 100 if len(df) >= 10 else 0
    ret_20d = (df["close"].iloc[-1] / df["close"].iloc[-20] - 1) * 100 if len(df) >= 20 else 0

    base_mask = df["date"] >= "2026-05-15"
    if base_mask.any():
        base_price = df[base_mask].iloc[0]["close"]
        ret_since_515 = (last_close / base_price - 1) * 100
    else:
        ret_since_515 = 0

    # MA
    df["MA5"] = df["close"].rolling(5).mean()
    df["MA10"] = df["close"].rolling(10).mean()
    df["MA20"] = df["close"].rolling(20).mean()
    df["MA60"] = df["close"].rolling(60).mean()

    # RSI
    delta = df["close"].diff()
    gain = delta.where(delta > 0, 0).rolling(14).mean()
    loss_val = (-delta.where(delta < 0, 0)).rolling(14).mean()
    rs_val = gain / loss_val.replace(0, 0.001)
    df["RSI14"] = 100 - (100 / (1 + rs_val))

    gain6 = delta.where(delta > 0, 0).rolling(6).mean()
    loss6 = (-delta.where(delta < 0, 0)).rolling(6).mean()
    rs6 = gain6 / loss6.replace(0, 0.001)
    df["RSI6"] = 100 - (100 / (1 + rs6))

    # MACD
    df["EMA12"] = df["close"].ewm(span=12).mean()
    df["EMA26"] = df["close"].ewm(span=26).mean()
    df["DIF"] = df["EMA12"] - df["EMA26"]
    df["DEA"] = df["DIF"].ewm(span=9).mean()
    df["MACD"] = (df["DIF"] - df["DEA"]) * 2

    # Bollinger
    df["BB_mid"] = df["close"].rolling(20).mean()
    df["BB_std"] = df["close"].rolling(20).std()
    df["BB_upper"] = df["BB_mid"] + 2 * df["BB_std"]
    df["BB_lower"] = df["BB_mid"] - 2 * df["BB_std"]
    bb_pos = (last_close - df["BB_lower"].iloc[-1]) / (df["BB_upper"].iloc[-1] - df["BB_lower"].iloc[-1]) * 100

    last = df.iloc[-1]
    prev = df.iloc[-2]

    # Capital flow
    df["inflow"] = df.apply(lambda r: r["amount"] if r["pctChg"] > 0 else 0, axis=1)
    df["outflow"] = df.apply(lambda r: r["amount"] if r["pctChg"] < 0 else 0, axis=1)

    net_5d = (df["inflow"].tail(5).sum() - df["outflow"].tail(5).sum()) / 1e8
    total_5d = (df["inflow"].tail(5).sum() + df["outflow"].tail(5).sum()) / 1e8
    net_ratio_5d = (net_5d / total_5d * 100) if total_5d > 0 else 0

    last3 = df.tail(3)
    net_3d = (last3[last3["pctChg"] > 0]["amount"].sum() - last3[last3["pctChg"] < 0]["amount"].sum()) / 1e8
    inflow_days_3d = (last3["pctChg"] > 0).sum()

    # Volume ratio
    vol_5d = df["volume"].tail(5).mean()
    vol_20d = df["volume"].tail(20).mean()
    vol_ratio = vol_5d / vol_20d if vol_20d > 0 else 1

    # MACD signal
    if last["DIF"] > last["DEA"] and prev["DIF"] <= prev["DEA"]:
        macd_signal = "GOLDEN CROSS (金叉)"
    elif last["DIF"] < last["DEA"] and prev["DIF"] >= prev["DEA"]:
        macd_signal = "DEAD CROSS (死叉)"
    elif last["DIF"] > last["DEA"] and last["MACD"] > 0:
        macd_signal = "BULLISH (多头)"
    elif last["DIF"] > last["DEA"]:
        macd_signal = "WEAKENING (多头减弱)"
    elif last["DIF"] < last["DEA"] and last["MACD"] < 0:
        macd_signal = "BEARISH (空头)"
    else:
        macd_signal = "RECOVERING (空头减弱)"

    # MA trend
    if last_close > last["MA5"] > last["MA10"] > last["MA20"]:
        ma_trend = "STRONG UP (多头排列)"
    elif last_close > last["MA5"] > last["MA20"]:
        ma_trend = "UP"
    elif last_close < last["MA5"] < last["MA10"] < last["MA20"]:
        ma_trend = "STRONG DOWN (空头排列)"
    elif last_close < last["MA5"] < last["MA20"]:
        ma_trend = "DOWN"
    else:
        ma_trend = "SIDEWAYS"

    print(f"\n  价格: {last_close:.2f}")
    print(f"  收益: 5d={ret_5d:+.2f}% | 10d={ret_10d:+.2f}% | 20d={ret_20d:+.2f}% | 5/15以来={ret_since_515:+.2f}%")
    print(f"  MA5: {last['MA5']:.2f} | MA10: {last['MA10']:.2f} | MA20: {last['MA20']:.2f}", end="")
    if not pd.isna(last["MA60"]):
        print(f" | MA60: {last['MA60']:.2f}")
    else:
        print()
    print(f"  MA趋势: {ma_trend}")
    print(f"  RSI6: {last['RSI6']:.1f} | RSI14: {last['RSI14']:.1f}")
    print(f"  MACD: DIF={last['DIF']:.2f} DEA={last['DEA']:.2f} MACD={last['MACD']:.4f} → {macd_signal}")
    print(f"  布林: {bb_pos:.0f}% | 量比5d/20d: {vol_ratio:.2f}")
    print(f"  换手率(最新): {last['turn']:.2f}%")
    print(f"  资金5d: {net_5d:+.2f}亿 ({net_ratio_5d:+.1f}%)")
    print(f"  近3日: {inflow_days_3d}/3天正流入, 净流入{net_3d:+.2f}亿")

    # Daily detail
    print(f"\n  每日明细 (5/15-5/23):")
    print(f"  {'日期':<12} {'收盘':>8} {'涨跌':>7} {'换手率':>6} {'净流入(亿)':>12} {'RSI14':>6}")
    recent = df[df["date"] >= "2026-05-15"]
    for _, row in recent.iterrows():
        inflow = row["amount"] if row["pctChg"] > 0 else 0
        outflow = row["amount"] if row["pctChg"] < 0 else 0
        net = (inflow - outflow) / 1e8
        signal = "✅" if row["pctChg"] > 0 else "❌" if row["pctChg"] < 0 else "➡️"
        print(f"  {row['date'].strftime('%Y-%m-%d'):<12} {row['close']:>8.2f} {row['pctChg']:>+6.2f}% {row['turn']:>5.2f}% {net:>+10.2f} {row['RSI14']:>6.1f} {signal}")

    # Support/Resistance
    recent_high = df["high"].tail(20).max()
    recent_low = df["low"].tail(20).min()
    print(f"\n  20日高点: {recent_high:.2f} | 20日低点: {recent_low:.2f}")

    # Score
    print(f"\n  --- 综合评估 ---")
    score = 0
    notes = []

    rsi = last["RSI14"]
    if rsi < 30: score += 7; notes.append(f"RSI {rsi:.0f} 超卖→买入信号")
    elif rsi < 40: score += 6; notes.append(f"RSI {rsi:.0f} 偏低→布局良机")
    elif rsi < 60: score += 5; notes.append(f"RSI {rsi:.0f} 中性")
    elif rsi < 70: score += 4; notes.append(f"RSI {rsi:.0f} 健康上涨")
    elif rsi < 80: score += 2; notes.append(f"RSI {rsi:.0f} 超买→注意回调")
    else: score += 0; notes.append(f"RSI {rsi:.0f} 极度超买→高风险")

    if net_ratio_5d > 40: score += 8; notes.append(f"资金5d强流入{net_ratio_5d:+.0f}%")
    elif net_ratio_5d > 20: score += 6; notes.append(f"资金5d中流入{net_ratio_5d:+.0f}%")
    elif net_ratio_5d > 5: score += 4; notes.append(f"资金5d弱流入{net_ratio_5d:+.0f}%")
    elif net_ratio_5d > -5: score += 2; notes.append(f"资金5d平衡{net_ratio_5d:+.0f}%")
    elif net_ratio_5d > -20: score += 0; notes.append(f"资金5d弱流出{net_ratio_5d:+.0f}%")
    else: score -= 2; notes.append(f"资金5d强流出{net_ratio_5d:+.0f}%")

    if "GOLDEN" in macd_signal: score += 8; notes.append("MACD金叉→强买")
    elif "BULLISH" in macd_signal: score += 5; notes.append("MACD多头→持有")
    elif "RECOVERING" in macd_signal: score += 2; notes.append("MACD空头减弱→关注")
    elif "WEAKENING" in macd_signal: score += 2; notes.append("MACD多头减弱→观望")
    elif "BEARISH" in macd_signal: score -= 2; notes.append("MACD空头→回避")
    elif "DEAD" in macd_signal: score -= 4; notes.append("MACD死叉→卖出")

    if "STRONG UP" in ma_trend: score += 6; notes.append("均线多头排列")
    elif "UP" in ma_trend: score += 4; notes.append("均线偏多")
    elif "SIDEWAYS" in ma_trend: score += 1; notes.append("均线横盘")
    elif "DOWN" in ma_trend: score -= 2; notes.append("均线偏空")

    if inflow_days_3d >= 3: score += 3; notes.append(f"近3日{inflow_days_3d}天正流入→资金确认")
    elif inflow_days_3d >= 2: score += 1; notes.append(f"近3日{inflow_days_3d}天正流入")
    else: score -= 1; notes.append(f"近3日仅{inflow_days_3d}天正流入→资金不足")

    # Volume
    if vol_ratio > 1.5 and ret_5d > 0: score += 3; notes.append("放量上涨")
    elif vol_ratio > 1.2 and ret_5d > 0: score += 2; notes.append("温和放量上涨")
    elif vol_ratio > 1.5 and ret_5d < 0: score -= 3; notes.append("放量下跌→危险")
    elif vol_ratio < 0.7: score -= 1; notes.append("缩量→关注度低")

    norm_score = max(0, min(100, (score + 6) / 48 * 100))
    if norm_score >= 80: action = "STRONG BUY"
    elif norm_score >= 65: action = "BUY"
    elif norm_score >= 50: action = "HOLD/BUY"
    elif norm_score >= 35: action = "HOLD"
    elif norm_score >= 20: action = "REDUCE"
    else: action = "SELL"

    for note in notes:
        print(f"    • {note}")
    print(f"    评分: {norm_score:.0f}/100 → {action}")

bs.logout()
