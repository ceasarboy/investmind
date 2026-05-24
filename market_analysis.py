"""Comprehensive market & stock analysis for PK review"""
import baostock as bs
import pandas as pd
import numpy as np

lg = bs.login()

# ============================================================
# Part 1: A-Share Market Index Trends (recent 30 days)
# ============================================================
print("=" * 80)
print("PART 1: A-SHARE MARKET INDEX TRENDS (Recent 30 Days)")
print("=" * 80)

indices = [
    ("sh.000001", "上证指数"),
    ("sz.399001", "深证成指"),
    ("sz.399006", "创业板指"),
    ("sh.000300", "沪深300"),
    ("sh.000016", "上证50"),
    ("sz.399673", "创业板50"),
]

for code, name in indices:
    rs = bs.query_history_k_data_plus(code,
        "date,close,volume,amount,pctChg",
        start_date="2026-04-20", end_date="2026-05-19",
        frequency="d", adjustflag="3")
    data_list = []
    while (rs.error_code == "0") & rs.next():
        data_list.append(rs.get_row_data())
    if data_list:
        df = pd.DataFrame(data_list, columns=rs.fields)
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date")
        df["close"] = df["close"].astype(float)
        df["pctChg"] = df["pctChg"].astype(float)

        start_price = df.iloc[0]["close"]
        end_price = df.iloc[-1]["close"]
        total_ret = (end_price / start_price - 1) * 100

        # Recent 5 days trend
        recent5 = df.tail(5)
        recent5_ret = (recent5.iloc[-1]["close"] / recent5.iloc[0]["close"] - 1) * 100

        # MA5, MA20
        df["MA5"] = df["close"].rolling(5).mean()
        df["MA20"] = df["close"].rolling(20).mean()
        last_ma5 = df["MA5"].iloc[-1]
        last_ma20 = df["MA20"].iloc[-1]

        # Trend signal
        if last_ma5 > last_ma20 and df["MA5"].iloc[-2] <= df["MA20"].iloc[-2]:
            signal = "GOLDEN CROSS"
        elif last_ma5 < last_ma20 and df["MA5"].iloc[-2] >= df["MA20"].iloc[-2]:
            signal = "DEAD CROSS"
        elif last_ma5 > last_ma20:
            signal = "BULLISH"
        else:
            signal = "BEARISH"

        print(f"\n  {name} ({code})")
        print(f"    30d Return: {total_ret:+.2f}% | 5d Return: {recent5_ret:+.2f}%")
        print(f"    Latest: {end_price:.2f} | MA5: {last_ma5:.2f} | MA20: {last_ma20:.2f}")
        print(f"    Signal: {signal}")
        print(f"    Recent 5 days:")
        for _, row in recent5.iterrows():
            print(f"      {row['date'].strftime('%m/%d')} Close:{row['close']:.2f} Chg:{row['pctChg']:+.2f}%")

# ============================================================
# Part 2: Stock Industry Classification
# ============================================================
print(f"\n{'='*80}")
print("PART 2: STOCK INDUSTRY CLASSIFICATION")
print("=" * 80)

stocks = [
    ("sh.600000", "浦发银行"), ("sh.601800", "中国交建"), ("sz.000877", "天山股份"),
    ("sh.601186", "中国铁建"), ("sh.600373", "中文传媒"), ("sh.600997", "开滦股份"),
    ("sh.601686", "友发集团"), ("sh.601166", "兴业银行"),
    ("sz.002050", "三花智控"), ("sz.002938", "鹏鼎控股"), ("sh.600584", "长电科技"),
    ("sh.688820", "盛合晶微"), ("sh.688212", "澳华内镜"), ("sz.003031", "中瓷电子"),
    ("sh.600941", "中国移动"), ("sh.600406", "国电南瑞"),
]

industry_map = {}
for code, name in stocks:
    rs = bs.query_stock_industry(code=code)
    while (rs.error_code == "0") & rs.next():
        row = rs.get_row_data()
        industry_map[code] = row
        break

print(f"\n  {'Stock':<10} {'Industry':<12} {'IndustryDetail':<16} {'Portfolio'}")
print(f"  {'-'*10} {'-'*12} {'-'*16} {'-'*8}")

ai_codes = {"sh.600000","sh.601800","sz.000877","sh.601186","sh.600373","sh.600997","sh.601686","sh.601166"}

for code, name in stocks:
    if code in industry_map and industry_map[code]:
        row = industry_map[code]
        industry = row[2] if len(row) > 2 else "N/A"
        detail = row[3] if len(row) > 3 else "N/A"
    else:
        industry = "N/A"
        detail = "N/A"
    portfolio = "AI" if code in ai_codes else "User"
    print(f"  {name:<10} {industry:<12} {detail:<16} {portfolio}")

# ============================================================
# Part 3: Individual Stock Technical Analysis (30 days)
# ============================================================
print(f"\n{'='*80}")
print("PART 3: INDIVIDUAL STOCK TECHNICAL ANALYSIS (30 Days)")
print("=" * 80)

for code, name in stocks:
    rs = bs.query_history_k_data_plus(code,
        "date,close,high,low,volume,amount,turn,pctChg",
        start_date="2026-04-20", end_date="2026-05-19",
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

        # Technical indicators
        df["MA5"] = df["close"].rolling(5).mean()
        df["MA10"] = df["close"].rolling(10).mean()
        df["MA20"] = df["close"].rolling(20).mean()

        # RSI 14
        delta = df["close"].diff()
        gain = delta.where(delta > 0, 0).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss.replace(0, 0.001)
        df["RSI14"] = 100 - (100 / (1 + rs))

        # Volume trend (recent 5d avg vs 20d avg)
        vol_5d = df["volume"].tail(5).mean()
        vol_20d = df["volume"].tail(20).mean()
        vol_ratio = vol_5d / vol_20d if vol_20d > 0 else 1

        # Amount trend
        amt_5d = df["amount"].tail(5).mean()
        amt_20d = df["amount"].tail(20).mean()

        # Price trend
        ret_5d = (df["close"].iloc[-1] / df["close"].iloc[-5] - 1) * 100 if len(df) >= 5 else 0
        ret_20d = (df["close"].iloc[-1] / df["close"].iloc[-20] - 1) * 100 if len(df) >= 20 else 0

        # MA signal
        last_close = df["close"].iloc[-1]
        last_ma5 = df["MA5"].iloc[-1]
        last_ma10 = df["MA10"].iloc[-1]
        last_ma20 = df["MA20"].iloc[-1]
        last_rsi = df["RSI14"].iloc[-1]

        # Trend assessment
        if last_close > last_ma5 > last_ma10 > last_ma20:
            trend = "STRONG UP"
        elif last_close > last_ma5 > last_ma20:
            trend = "UP"
        elif last_close < last_ma5 < last_ma10 < last_ma20:
            trend = "STRONG DOWN"
        elif last_close < last_ma5 < last_ma20:
            trend = "DOWN"
        else:
            trend = "SIDEWAYS"

        # RSI signal
        if last_rsi > 70:
            rsi_signal = "OVERBOUGHT"
        elif last_rsi < 30:
            rsi_signal = "OVERSOLD"
        else:
            rsi_signal = "NEUTRAL"

        # Volume signal
        if vol_ratio > 1.5:
            vol_signal = "VOLUME SURGE"
        elif vol_ratio > 1.2:
            vol_signal = "VOLUME UP"
        elif vol_ratio < 0.8:
            vol_signal = "VOLUME SHRINK"
        else:
            vol_signal = "NORMAL"

        portfolio = "AI" if code in ai_codes else "User"

        print(f"\n  {name} ({code}) [{portfolio}]")
        print(f"    Price: {last_close:.2f} | 5d: {ret_5d:+.2f}% | 20d: {ret_20d:+.2f}%")
        print(f"    MA5: {last_ma5:.2f} | MA10: {last_ma10:.2f} | MA20: {last_ma20:.2f}")
        print(f"    RSI14: {last_rsi:.1f} ({rsi_signal}) | VolRatio: {vol_ratio:.2f} ({vol_signal})")
        print(f"    Trend: {trend}")

# ============================================================
# Part 4: Capital Flow Proxy (Amount/Volume trend analysis)
# ============================================================
print(f"\n{'='*80}")
print("PART 4: CAPITAL FLOW PROXY (Amount Trend Analysis)")
print("=" * 80)

print(f"\n  Using daily amount trend as capital flow proxy:")
print(f"  - Amount increasing = capital inflow")
print(f"  - Amount decreasing = capital outflow")
print(f"\n  {'Stock':<10} {'5d Avg Amount':>14} {'20d Avg Amount':>14} {'Flow':>8} {'Price Trend':>12}")
print(f"  {'-'*10} {'-'*14} {'-'*14} {'-'*8} {'-'*12}")

flow_data = []
for code, name in stocks:
    rs = bs.query_history_k_data_plus(code,
        "date,close,amount",
        start_date="2026-04-20", end_date="2026-05-19",
        frequency="d", adjustflag="3")
    data_list = []
    while (rs.error_code == "0") & rs.next():
        data_list.append(rs.get_row_data())
    if data_list:
        df = pd.DataFrame(data_list, columns=rs.fields)
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date")
        df["amount"] = df["amount"].astype(float)
        df["close"] = df["close"].astype(float)

        amt_5d = df["amount"].tail(5).mean() / 1e8
        amt_20d = df["amount"].tail(20).mean() / 1e8 if len(df) >= 20 else amt_5d
        amt_ratio = amt_5d / amt_20d if amt_20d > 0 else 1

        ret_5d = (df["close"].iloc[-1] / df["close"].iloc[-5] - 1) * 100 if len(df) >= 5 else 0

        if amt_ratio > 1.3 and ret_5d > 0:
            flow = "INFLOW"
        elif amt_ratio > 1.1 and ret_5d > 0:
            flow = "INFLOW+"
        elif amt_ratio < 0.7 and ret_5d < 0:
            flow = "OUTFLOW"
        elif amt_ratio < 0.9 and ret_5d < 0:
            flow = "OUTFLOW-"
        else:
            flow = "NEUTRAL"

        portfolio = "AI" if code in ai_codes else "User"
        flow_data.append({
            "name": name, "portfolio": portfolio,
            "amt_5d": amt_5d, "amt_20d": amt_20d,
            "flow": flow, "ret_5d": ret_5d
        })

        print(f"  {name:<10} {amt_5d:>12.2f}亿 {amt_20d:>12.2f}亿 {flow:>8} {ret_5d:>+10.2f}%")

# Summary
print(f"\n{'='*80}")
print("PART 5: SUMMARY & RECOMMENDATIONS")
print("=" * 80)

inflow_stocks = [s for s in flow_data if "INFLOW" in s["flow"]]
outflow_stocks = [s for s in flow_data if "OUTFLOW" in s["flow"]]

print(f"\n  Capital INFLOW stocks ({len(inflow_stocks)}):")
for s in inflow_stocks:
    print(f"    {s['name']:<10} [{s['portfolio']}] 5d: {s['ret_5d']:+.2f}%")

print(f"\n  Capital OUTFLOW stocks ({len(outflow_stocks)}):")
for s in outflow_stocks:
    print(f"    {s['name']:<10} [{s['portfolio']}] 5d: {s['ret_5d']:+.2f}%")

bs.logout()
