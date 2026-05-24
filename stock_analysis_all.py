"""Comprehensive stock analysis - ALL stocks with corrected scoring"""
import baostock as bs
import pandas as pd
import numpy as np

lg = bs.login()

# All stocks to analyze
all_stocks = [
    # AI Portfolio
    ("sh.600000", "浦发银行", "银行", "AI"),
    ("sh.601800", "中国交建", "基建", "AI"),
    ("sz.000877", "天山股份", "建材", "AI"),
    ("sh.601186", "中国铁建", "基建", "AI"),
    ("sh.600373", "中文传媒", "传媒", "AI/USER"),
    ("sh.600997", "开滦股份", "煤炭", "AI"),
    ("sh.601686", "友发集团", "钢铁", "AI"),
    ("sh.601166", "兴业银行", "银行", "AI"),
    # User Portfolio
    ("sz.002050", "三花智控", "设备", "USER"),
    ("sz.002938", "鹏鼎控股", "PCB", "USER"),
    ("sh.600584", "长电科技", "封测", "USER"),
    ("sh.688820", "盛合晶微", "封测", "USER"),
    ("sh.688212", "澳华内镜", "医疗器械", "USER"),
    ("sz.003031", "中瓷电子", "光模块", "USER"),
    ("sh.600941", "中国移动", "运营商", "USER"),
    ("sh.600406", "国电南瑞", "电力设备", "USER"),
    # New Analysis
    ("sh.688561", "奇安信", "网络安全", "NEW"),
    ("sh.688047", "龙芯中科", "国产CPU", "NEW"),
    ("sh.688041", "海光信息", "国产GPU", "NEW"),
    ("sh.603893", "瑞芯微", "AIoT SoC", "NEW"),
    # Edge AI Chips
    ("sh.688521", "芯原股份", "芯片IP", "EDGE"),
    ("sz.300613", "富瀚微", "安防芯片", "EDGE"),
    ("sz.300458", "全志科技", "AIoT SoC", "EDGE"),
    ("sz.300782", "卓胜微", "射频芯片", "EDGE"),
    ("sh.688049", "晶晨股份", "机顶盒SoC", "EDGE"),
    ("sh.688396", "华润微", "功率半导体", "EDGE"),
    ("sz.300223", "北京君正", "存储+处理器", "EDGE"),
    ("sh.688008", "澜起科技", "内存接口", "EDGE"),
    ("sh.688012", "中微半导", "MCU芯片", "EDGE"),
    ("sh.688256", "寒武纪", "AI芯片", "EDGE"),
]

print("=" * 100)
print("COMPREHENSIVE STOCK ANALYSIS - CORRECTED SCORING (2026-05-19)")
print("=" * 100)

results = []

for code, name, sector, group in all_stocks:
    rs = bs.query_history_k_data_plus(code,
        "date,close,high,low,volume,amount,turn,pctChg",
        start_date="2025-12-01", end_date="2026-05-19",
        frequency="d", adjustflag="3")
    data_list = []
    while (rs.error_code == "0") & rs.next():
        data_list.append(rs.get_row_data())

    if not data_list:
        continue

    df = pd.DataFrame(data_list, columns=rs.fields)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date")
    for col in ["close", "high", "low", "volume", "amount", "turn", "pctChg"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["close"])

    last_close = df["close"].iloc[-1]
    ret_5d = (df["close"].iloc[-1] / df["close"].iloc[-5] - 1) * 100 if len(df) >= 5 else 0
    ret_20d = (df["close"].iloc[-1] / df["close"].iloc[-20] - 1) * 100 if len(df) >= 20 else 0
    ret_60d = (df["close"].iloc[-1] / df["close"].iloc[-60] - 1) * 100 if len(df) >= 60 else 0

    # Moving Averages
    df["MA5"] = df["close"].rolling(5).mean()
    df["MA10"] = df["close"].rolling(10).mean()
    df["MA20"] = df["close"].rolling(20).mean()
    df["MA60"] = df["close"].rolling(60).mean()

    last_ma5 = df["MA5"].iloc[-1]
    last_ma10 = df["MA10"].iloc[-1]
    last_ma20 = df["MA20"].iloc[-1]
    last_ma60 = df["MA60"].iloc[-1] if not pd.isna(df["MA60"].iloc[-1]) else last_ma20

    # MA trend
    if last_close > last_ma5 > last_ma10 > last_ma20:
        ma_trend = "STRONG_UP"
    elif last_close > last_ma5 > last_ma20:
        ma_trend = "UP"
    elif last_close < last_ma5 < last_ma10 < last_ma20:
        ma_trend = "STRONG_DOWN"
    elif last_close < last_ma5 < last_ma20:
        ma_trend = "DOWN"
    else:
        ma_trend = "SIDEWAYS"

    # RSI14
    delta = df["close"].diff()
    gain = delta.where(delta > 0, 0).rolling(14).mean()
    loss_val = (-delta.where(delta < 0, 0)).rolling(14).mean()
    rs_val = gain / loss_val.replace(0, 0.001)
    df["RSI14"] = 100 - (100 / (1 + rs_val))
    last_rsi = df["RSI14"].iloc[-1]

    # MACD
    df["EMA12"] = df["close"].ewm(span=12).mean()
    df["EMA26"] = df["close"].ewm(span=26).mean()
    df["DIF"] = df["EMA12"] - df["EMA26"]
    df["DEA"] = df["DIF"].ewm(span=9).mean()
    df["MACD"] = (df["DIF"] - df["DEA"]) * 2

    last_dif = df["DIF"].iloc[-1]
    last_dea = df["DEA"].iloc[-1]
    prev_dif = df["DIF"].iloc[-2]
    prev_dea = df["DEA"].iloc[-2]

    if last_dif > last_dea and prev_dif <= prev_dea:
        macd_signal = "GOLDEN_CROSS"
    elif last_dif < last_dea and prev_dif >= prev_dea:
        macd_signal = "DEAD_CROSS"
    elif last_dif > last_dea and df["MACD"].iloc[-1] > 0:
        macd_signal = "BULLISH"
    elif last_dif > last_dea:
        macd_signal = "WEAKENING"
    elif last_dif < last_dea and df["MACD"].iloc[-1] < 0:
        macd_signal = "BEARISH"
    else:
        macd_signal = "RECOVERING"

    # Bollinger
    df["BB_mid"] = df["close"].rolling(20).mean()
    df["BB_std"] = df["close"].rolling(20).std()
    df["BB_upper"] = df["BB_mid"] + 2 * df["BB_std"]
    df["BB_lower"] = df["BB_mid"] - 2 * df["BB_std"]
    bb_pos = (last_close - df["BB_lower"].iloc[-1]) / (df["BB_upper"].iloc[-1] - df["BB_lower"].iloc[-1]) * 100

    # Volume
    vol_5d = df["volume"].tail(5).mean()
    vol_20d = df["volume"].tail(20).mean()
    vol_ratio = vol_5d / vol_20d if vol_20d > 0 else 1

    # Capital Flow
    df["inflow"] = df.apply(lambda r: r["amount"] if r["pctChg"] > 0 else 0, axis=1)
    df["outflow"] = df.apply(lambda r: r["amount"] if r["pctChg"] < 0 else 0, axis=1)
    net_5d = (df["inflow"].tail(5).sum() - df["outflow"].tail(5).sum()) / 1e8
    total_5d = (df["inflow"].tail(5).sum() + df["outflow"].tail(5).sum()) / 1e8
    net_ratio_5d = (net_5d / total_5d * 100) if total_5d > 0 else 0

    # Last 2 days flow
    last2 = df.tail(2)
    net_2d = (last2[last2["pctChg"] > 0]["amount"].sum() - last2[last2["pctChg"] < 0]["amount"].sum()) / 1e8
    both_inflow = all(last2["pctChg"] > 0)

    # Support/Resistance
    recent_high_20 = df["high"].tail(20).max()
    recent_low_20 = df["low"].tail(20).min()

    # ============================================================
    # CORRECTED SCORING SYSTEM
    # ============================================================
    score = 0
    details = {}

    # 1. RSI Score (corrected: oversold = buy signal)
    if last_rsi < 20:
        rsi_score = 8   # Extreme oversold = strong buy
        rsi_note = "极度超卖→强买"
    elif last_rsi < 30:
        rsi_score = 7   # Oversold = buy
        rsi_note = "超卖→买入"
    elif last_rsi < 40:
        rsi_score = 6   # Near oversold = good entry
        rsi_note = "偏低→布局良机"
    elif last_rsi < 50:
        rsi_score = 5   # Below neutral
        rsi_note = "中性偏弱"
    elif last_rsi < 60:
        rsi_score = 5   # Above neutral
        rsi_note = "中性偏强"
    elif last_rsi < 70:
        rsi_score = 4   # Healthy uptrend
        rsi_note = "健康上涨"
    elif last_rsi < 80:
        rsi_score = 2   # Overbought = caution
        rsi_note = "超买→注意回调"
    elif last_rsi < 90:
        rsi_score = 0   # Extreme overbought = danger
        rsi_note = "极度超买→高风险"
    else:
        rsi_score = -2  # Bubble territory
        rsi_note = "泡沫→极度危险"
    score += rsi_score
    details["RSI"] = (rsi_score, rsi_note)

    # 2. Capital Flow Score
    if net_ratio_5d > 40:
        flow_score = 8
        flow_note = "强流入"
    elif net_ratio_5d > 20:
        flow_score = 6
        flow_note = "中流入"
    elif net_ratio_5d > 5:
        flow_score = 4
        flow_note = "弱流入"
    elif net_ratio_5d > -5:
        flow_score = 2
        flow_note = "平衡"
    elif net_ratio_5d > -20:
        flow_score = 0
        flow_note = "弱流出"
    elif net_ratio_5d > -40:
        flow_score = -2
        flow_note = "中流出"
    else:
        flow_score = -4
        flow_note = "强流出"
    score += flow_score
    details["Flow"] = (flow_score, flow_note)

    # 3. MACD Score
    macd_scores = {
        "GOLDEN_CROSS": 8,
        "BULLISH": 5,
        "WEAKENING": 2,
        "RECOVERING": 2,
        "BEARISH": -2,
        "DEAD_CROSS": -4,
    }
    macd_score = macd_scores.get(macd_signal, 0)
    macd_notes = {
        "GOLDEN_CROSS": "金叉→强买",
        "BULLISH": "多头→持有",
        "WEAKENING": "多头减弱→观望",
        "RECOVERING": "空头减弱→关注",
        "BEARISH": "空头→回避",
        "DEAD_CROSS": "死叉→卖出",
    }
    macd_note = macd_notes.get(macd_signal, "中性")
    score += macd_score
    details["MACD"] = (macd_score, macd_note)

    # 4. MA Trend Score
    ma_scores = {"STRONG_UP": 6, "UP": 4, "SIDEWAYS": 1, "DOWN": -2, "STRONG_DOWN": -4}
    ma_score = ma_scores.get(ma_trend, 0)
    score += ma_score
    details["Trend"] = (ma_score, ma_trend)

    # 5. Volume Score
    if vol_ratio > 1.5 and ret_5d > 0:
        vol_score = 3  # 放量上涨
        vol_note = "放量上涨"
    elif vol_ratio > 1.2 and ret_5d > 0:
        vol_score = 2
        vol_note = "温和放量"
    elif vol_ratio < 0.7:
        vol_score = -1  # 缩量
        vol_note = "缩量"
    elif vol_ratio > 1.5 and ret_5d < 0:
        vol_score = -3  # 放量下跌
        vol_note = "放量下跌"
    else:
        vol_score = 0
        vol_note = "正常"
    score += vol_score
    details["Vol"] = (vol_score, vol_note)

    # 6. Last 2 days flow bonus
    if both_inflow and net_2d > 0:
        score += 2
        details["Recent"] = (2, "近2日资金正流入")
    elif not both_inflow and net_2d < 0:
        score += -2
        details["Recent"] = (-2, "近2日资金流出")
    else:
        details["Recent"] = (0, "近2日资金分化")

    # Max score ~35, min ~ -12
    # Normalize to 0-100
    norm_score = max(0, min(100, (score + 12) / 47 * 100))

    # Action
    if norm_score >= 80:
        action = "STRONG BUY"
    elif norm_score >= 65:
        action = "BUY"
    elif norm_score >= 50:
        action = "HOLD/BUY"
    elif norm_score >= 35:
        action = "HOLD"
    elif norm_score >= 20:
        action = "REDUCE"
    else:
        action = "SELL"

    results.append({
        "name": name, "code": code, "sector": sector, "group": group,
        "price": last_close, "ret_5d": ret_5d, "ret_20d": ret_20d, "ret_60d": ret_60d,
        "rsi": last_rsi, "net_ratio_5d": net_ratio_5d, "net_5d": net_5d,
        "macd_signal": macd_signal, "ma_trend": ma_trend,
        "vol_ratio": vol_ratio, "bb_pos": bb_pos,
        "both_inflow": both_inflow, "net_2d": net_2d,
        "score": score, "norm_score": norm_score, "action": action,
        "details": details,
        "recent_high": recent_high_20, "recent_low": recent_low_20,
    })

# ============================================================
# Print Results by Group
# ============================================================
for group_name, group_label in [("AI", "AI组合(纯价值)"), ("USER", "用户组合(成长+价值)"), ("NEW", "新增分析"), ("EDGE", "端侧AI芯片"), ("AI/USER", "共有")]:
    group_results = [r for r in results if r["group"] == group_name]
    if not group_results:
        continue

    print(f"\n{'='*100}")
    print(f"  {group_label}")
    print(f"{'='*100}")
    print(f"  {'Stock':<10} {'Sector':<10} {'Price':>8} {'5d%':>7} {'20d%':>7} {'RSI':>5} {'Flow5d':>7} {'MACD':<8} {'Score':>5} {'Action'}")
    print(f"  {'-'*10} {'-'*10} {'-'*8} {'-'*7} {'-'*7} {'-'*5} {'-'*7} {'-'*8} {'-'*5} {'-'*15}")

    for r in sorted(group_results, key=lambda x: x["norm_score"], reverse=True):
        print(f"  {r['name']:<10} {r['sector']:<10} {r['price']:>8.2f} {r['ret_5d']:>+6.2f}% {r['ret_20d']:>+6.2f}% {r['rsi']:>5.1f} {r['net_ratio_5d']:>+6.1f}% {r['macd_signal']:<8} {r['norm_score']:>5.0f} {r['action']}")

    # Detail for each stock
    for r in sorted(group_results, key=lambda x: x["norm_score"], reverse=True):
        print(f"\n  {r['name']} ({r['code']}) [{r['sector']}] Score: {r['norm_score']:.0f}/100 → {r['action']}")
        for key, (val, note) in r["details"].items():
            print(f"    {key:<8} {val:>+3d}  {note}")
        print(f"    60d Ret: {r['ret_60d']:+.2f}% | BB: {r['bb_pos']:.0f}% | VolRatio: {r['vol_ratio']:.2f}")
        print(f"    20d High: {r['recent_high']:.2f} | 20d Low: {r['recent_low']:.2f}")

# ============================================================
# Overall Ranking
# ============================================================
print(f"\n{'='*100}")
print(f"  OVERALL RANKING (All {len(results)} Stocks)")
print(f"{'='*100}")

results.sort(key=lambda x: x["norm_score"], reverse=True)
print(f"\n  {'Rank':>4} {'Stock':<10} {'Group':<6} {'Sector':<10} {'Score':>5} {'RSI':>5} {'Flow5d':>7} {'MACD':<10} {'Action'}")
print(f"  {'-'*4} {'-'*10} {'-'*6} {'-'*10} {'-'*5} {'-'*5} {'-'*7} {'-'*10} {'-'*15}")

for i, r in enumerate(results, 1):
    print(f"  {i:>4} {r['name']:<10} {r['group']:<6} {r['sector']:<10} {r['norm_score']:>5.0f} {r['rsi']:>5.1f} {r['net_ratio_5d']:>+6.1f}% {r['macd_signal']:<10} {r['action']}")

# ============================================================
# Key Insights
# ============================================================
print(f"\n{'='*100}")
print(f"  KEY INSIGHTS")
print(f"{'='*100}")

buy_stocks = [r for r in results if r["action"] in ("STRONG BUY", "BUY")]
hold_buy = [r for r in results if r["action"] == "HOLD/BUY"]
sell_stocks = [r for r in results if r["action"] in ("SELL", "REDUCE")]

print(f"\n  STRONG BUY / BUY ({len(buy_stocks)}):")
for r in buy_stocks:
    print(f"    {r['name']:<10} [{r['group']}] {r['sector']} Score:{r['norm_score']:.0f} RSI:{r['rsi']:.0f} Flow:{r['net_ratio_5d']:+.0f}%")

print(f"\n  HOLD/BUY ({len(hold_buy)}):")
for r in hold_buy:
    print(f"    {r['name']:<10} [{r['group']}] {r['sector']} Score:{r['norm_score']:.0f} RSI:{r['rsi']:.0f} Flow:{r['net_ratio_5d']:+.0f}%")

print(f"\n  REDUCE / SELL ({len(sell_stocks)}):")
for r in sell_stocks:
    print(f"    {r['name']:<10} [{r['group']}] {r['sector']} Score:{r['norm_score']:.0f} RSI:{r['rsi']:.0f} Flow:{r['net_ratio_5d']:+.0f}%")

bs.logout()
