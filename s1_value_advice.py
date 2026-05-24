"""S1 Value Strategy - Portfolio Diagnosis & Rebalancing Advice"""
import sys, logging, os
logging.basicConfig(level=logging.WARNING)
import numpy as np
import pandas as pd

sys.path.insert(0, 'd:/trandingagent/deer-flow/skills/custom/factor-analysis')
from tools.local_data_store import _read_csv, _build_csv_ticker_map

CURRENT_HOLDINGS = {
    "688820": {"name": "盛合晶微", "value": 35000},
    "601689": {"name": "拓普集团", "value": 34000},
    "600584": {"name": "长电科技", "value": 23000},
    "002050": {"name": "三花智控", "value": 26000},
    "002361": {"name": "神剑股份", "value": 15000},
    "600410": {"name": "华胜天成", "value": 15000},
    "002938": {"name": "鹏鼎控股", "value": 60000},
    "003031": {"name": "中瓷电子", "value": 32000},
    "688212": {"name": "澳华内镜", "value": 140000},
}

VALUE_CONFIG = {
    "pb_ratio": {"weight": 0.30, "direction": -1},
    "turnover_rate": {"weight": 0.25, "direction": -1},
    "Momentum_6M": {"weight": 0.20, "direction": -1},
    "dv_ttm_ratio": {"weight": 0.15, "direction": 1},
    "Volatility": {"weight": 0.10, "direction": -1},
}

MIN_DATA_DAYS = 120


def load_all_stocks():
    ticker_map = _build_csv_ticker_map()
    all_data = {}
    name_map = {}
    for ticker in ticker_map:
        df = _read_csv(ticker)
        if df.empty or len(df) < MIN_DATA_DAYS:
            continue
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()
        all_data[ticker] = df
        if "name" in df.columns:
            last_name = str(df["name"].dropna().iloc[-1]) if len(df["name"].dropna()) > 0 else ticker
            name_map[ticker] = last_name
        else:
            name_map[ticker] = ticker
    return all_data, name_map


def calc_factors(df):
    close = df["close"]
    vol = df.get("volume_lots", pd.Series(dtype=float))
    turnover = df.get("turnover_rate", pd.Series(dtype=float))
    pb = df.get("pb_ratio", pd.Series(dtype=float))
    div_ttm = df.get("dividend_yield_ttm", pd.Series(dtype=float))
    pe_ttm = df.get("pe_ttm", pd.Series(dtype=float))
    total_mv = df.get("total_mv", pd.Series(dtype=float))

    factors = {}

    if len(close) >= 133 and close.iloc[-133] > 0:
        factors["Momentum_6M"] = (close.iloc[-1] / close.iloc[-133] - 1) * 100
    if len(close) >= 23 and close.iloc[-23] > 0:
        factors["Momentum_1M"] = (close.iloc[-1] / close.iloc[-23] - 1) * 100

    if len(close) >= 21:
        ret = close.pct_change(fill_method=None).dropna()
        if len(ret) >= 20:
            factors["Volatility"] = float(ret.iloc[-20:].std() * np.sqrt(252) * 100)

    if len(close) >= 15:
        delta = close.diff()
        gain = delta.clip(lower=0).rolling(14).mean()
        loss = (-delta.clip(upper=0)).rolling(14).mean()
        rs = gain / (loss + 1e-10)
        rsi = 100 - (100 / (1 + rs))
        if pd.notna(rsi.iloc[-1]):
            factors["RSI14"] = float(rsi.iloc[-1])

    if turnover is not None and len(turnover) > 0:
        last_tr = turnover.dropna().iloc[-1] if len(turnover.dropna()) > 0 else None
        if last_tr is not None and pd.notna(last_tr):
            factors["turnover_rate"] = float(last_tr)

    if pb is not None and len(pb) > 0:
        last_pb = pb.dropna().iloc[-1] if len(pb.dropna()) > 0 else None
        if last_pb is not None and pd.notna(last_pb) and last_pb > 0:
            factors["pb_ratio"] = float(last_pb)

    if div_ttm is not None and len(div_ttm) > 0:
        last_div = div_ttm.dropna().iloc[-1] if len(div_ttm.dropna()) > 0 else None
        if last_div is not None and pd.notna(last_div):
            factors["dv_ttm_ratio"] = float(last_div)

    if pe_ttm is not None and len(pe_ttm) > 0:
        last_pe = pe_ttm.dropna().iloc[-1] if len(pe_ttm.dropna()) > 0 else None
        if last_pe is not None and pd.notna(last_pe) and last_pe > 0:
            factors["pe_ttm"] = float(last_pe)

    if total_mv is not None and len(total_mv) > 0:
        last_mv = total_mv.dropna().iloc[-1] if len(total_mv.dropna()) > 0 else None
        if last_mv is not None and pd.notna(last_mv):
            factors["total_mv"] = float(last_mv)

    if vol is not None and len(vol) >= 6:
        avg5 = vol.iloc[-6:-1].mean()
        if avg5 > 0 and pd.notna(vol.iloc[-1]):
            factors["volume_ratio"] = float(vol.iloc[-1] / avg5)

    factors["close"] = float(close.iloc[-1])
    return {k: v for k, v in factors.items() if v is not None and pd.notna(v) and np.isfinite(v)}


def score_value(factor_data):
    df = pd.DataFrame(factor_data).T
    if df.empty:
        return pd.DataFrame()
    available = [c for c in VALUE_CONFIG.keys() if c in df.columns]
    if len(available) < 2:
        return pd.DataFrame()
    valid_mask = df[available].notna().sum(axis=1) >= 2
    scoring_df = df[valid_mask].copy()
    for col in available:
        cfg = VALUE_CONFIG[col]
        series = scoring_df[col].dropna()
        if len(series) < 5:
            continue
        q_low, q_high = series.quantile(0.01), series.quantile(0.99)
        clipped = scoring_df[col].clip(lower=q_low, upper=q_high)
        ranked = clipped.rank(pct=True)
        if cfg["direction"] == -1:
            ranked = 1 - ranked
        scoring_df[f"{col}_score"] = ranked * cfg["weight"]
    score_cols = [f"{col}_score" for col in available if f"{col}_score" in scoring_df.columns]
    if score_cols:
        scoring_df["value_score"] = scoring_df[score_cols].sum(axis=1)
    return scoring_df


def main():
    print("Loading stock data...")
    all_data, name_map = load_all_stocks()
    print(f"  Loaded {len(all_data)} stocks")

    total_value = sum(h["value"] for h in CURRENT_HOLDINGS.values())

    print(f"\n{'='*90}")
    print(f"  CURRENT HOLDINGS ANALYSIS (S1 Value Strategy)")
    print(f"{'='*90}")
    print(f"\n  Total portfolio: {total_value/10000:.1f}万")

    print(f"\n  {'Name':<10} {'Ticker':<8} {'Value':>8} {'Weight':>8} {'PB':>8} {'Turnover':>8} {'6M Mom':>8} {'DivTTM':>8} {'Vol':>6} {'MktCap(亿)':>10}")
    print(f"  {'-'*10} {'-'*8} {'-'*8} {'-'*8} {'-'*8} {'-'*8} {'-'*8} {'-'*8} {'-'*6} {'-'*10}")

    for ticker, info in CURRENT_HOLDINGS.items():
        name = info["name"]
        value = info["value"]
        weight = value / total_value * 100
        if ticker in all_data:
            f = calc_factors(all_data[ticker])
            mv_yi = f.get("total_mv", 0) / 100000000 if f.get("total_mv") else 0
            print(f"  {name:<10} {ticker:<8} {value/10000:>7.1f}万 {weight:>7.1f}% {f.get('pb_ratio', 0):>8.2f} {f.get('turnover_rate', 0):>8.2f} {f.get('Momentum_6M', 0):>+8.2f} {f.get('dv_ttm_ratio', 0):>8.2f} {f.get('Volatility', 0):>6.1f} {mv_yi:>10.1f}")
        else:
            print(f"  {name:<10} {ticker:<8} {value/10000:>7.1f}万 {weight:>7.1f}% --- NO DATA ---")

    print(f"\n{'='*90}")
    print(f"  SCORING ALL STOCKS WITH VALUE FACTORS")
    print(f"{'='*90}")

    all_factors = {}
    for ticker in all_data:
        try:
            f = calc_factors(all_data[ticker])
            if f and len(f) >= 3:
                all_factors[ticker] = f
        except:
            pass

    print(f"  Scored {len(all_factors)} stocks with value factors")

    scoring_df = score_value(all_factors)
    if scoring_df.empty:
        print("  ERROR: No stocks scored")
        return

    scoring_df = scoring_df.sort_values("value_score", ascending=False)

    scoring_df["name"] = pd.Series(name_map)
    for ticker in scoring_df.index:
        if ticker not in name_map:
            scoring_df.loc[ticker, "name"] = ticker

    print(f"\n  TOP 20 VALUE STOCKS:")
    print(f"  {'Rk':<4} {'Name':<12} {'Ticker':<8} {'Close':>8} {'PB':>6} {'Turn':>6} {'6M Mom':>8} {'DivTTM':>6} {'Vol':>5} {'MV(亿)':>8} {'Score':>8}")
    print(f"  {'-'*4} {'-'*12} {'-'*8} {'-'*8} {'-'*6} {'-'*6} {'-'*8} {'-'*6} {'-'*5} {'-'*8} {'-'*8}")
    for rank, (ticker, row) in enumerate(scoring_df.head(20).iterrows(), 1):
        nm = row.get("name", ticker)
        mv = row.get("total_mv", 0) / 100000000 if pd.notna(row.get("total_mv")) else 0
        print(f"  {rank:<4} {nm:<12} {ticker:<8} {row.get('close',0):>8.2f} {row.get('pb_ratio',0):>6.2f} {row.get('turnover_rate',0):>6.2f} {row.get('Momentum_6M',0):>+8.2f} {row.get('dv_ttm_ratio',0):>6.2f} {row.get('Volatility',0):>5.1f} {mv:>8.1f} {row['value_score']:>8.4f}")

    print(f"\n  CURRENT HOLDINGS IN VALUE RANKING:")
    print(f"  {'Name':<12} {'Ticker':<8} {'Rank':>10} {'Score':>10} {'Status':<20}")
    print(f"  {'-'*12} {'-'*8} {'-'*10} {'-'*10} {'-'*20}")
    for ticker, info in CURRENT_HOLDINGS.items():
        name = info["name"]
        if ticker in scoring_df.index:
            rank = scoring_df.index.get_loc(ticker) + 1
            score = scoring_df.loc[ticker, "value_score"]
            total = len(scoring_df)
            pct = rank / total * 100
            if rank <= 8:
                status = "KEEP (Top8)"
            elif rank <= 30:
                status = "Borderline"
            else:
                status = "SELL (Low Value)"
            print(f"  {name:<12} {ticker:<8} {rank:>6}/{total:<4} {score:>10.4f} {status:<20}")
        else:
            print(f"  {name:<12} {ticker:<8} {'N/A':>10} {'N/A':>10} {'NOT SCORED':<20}")

    top8 = scoring_df.head(8)
    print(f"\n{'='*90}")
    print(f"  REBALANCING ADVICE (S1 Pure Value, 8 stocks, equal weight)")
    print(f"{'='*90}")

    target_per_stock = total_value / 8
    print(f"\n  Target per stock: {target_per_stock/10000:.2f}万 (equal weight)")

    top8_tickers = set(top8.index)
    sell_total = 0
    buy_total = 0

    print(f"\n  --- SELL ---")
    for ticker, info in CURRENT_HOLDINGS.items():
        name = info["name"]
        value = info["value"]
        if ticker not in top8_tickers:
            sell_total += value
            if ticker in scoring_df.index:
                rank = scoring_df.index.get_loc(ticker) + 1
                print(f"  SELL {name}({ticker}) {value/10000:.2f}万 -> Value rank #{rank}")
            else:
                print(f"  SELL {name}({ticker}) {value/10000:.2f}万 -> Not in value universe")

    print(f"\n  --- HOLD / ADJUST ---")
    for ticker, info in CURRENT_HOLDINGS.items():
        name = info["name"]
        value = info["value"]
        if ticker in top8_tickers:
            diff = target_per_stock - value
            if diff > 5000:
                buy_total += diff
                print(f"  BUY MORE {name}({ticker}) +{diff/10000:.2f}万 (current {value/10000:.2f}万 -> target {target_per_stock/10000:.2f}万)")
            elif diff < -5000:
                sell_total += abs(diff)
                print(f"  SELL PART {name}({ticker}) -{abs(diff)/10000:.2f}万 (current {value/10000:.2f}万 -> target {target_per_stock/10000:.2f}万)")
            else:
                print(f"  HOLD {name}({ticker}) {value/10000:.2f}万 (close to target)")

    print(f"\n  --- BUY NEW ---")
    for ticker in top8.index:
        if ticker not in CURRENT_HOLDINGS:
            name = name_map.get(ticker, ticker)
            buy_total += target_per_stock
            rank = scoring_df.index.get_loc(ticker) + 1
            print(f"  BUY {name}({ticker}) {target_per_stock/10000:.2f}万 -> Value rank #{rank}")

    print(f"\n  Summary: Sell {sell_total/10000:.2f}万, Buy {buy_total/10000:.2f}万")

    print(f"\n{'='*90}")
    print(f"  TARGET PORTFOLIO (S1 Pure Value Top8)")
    print(f"{'='*90}")
    print(f"\n  {'Rk':<4} {'Name':<12} {'Ticker':<8} {'Alloc(万)':>10} {'Close':>8} {'PB':>6} {'DivTTM':>6} {'MV(亿)':>8} {'Score':>8}")
    print(f"  {'-'*4} {'-'*12} {'-'*8} {'-'*10} {'-'*8} {'-'*6} {'-'*6} {'-'*8} {'-'*8}")
    for rank, (ticker, row) in enumerate(top8.iterrows(), 1):
        nm = name_map.get(ticker, ticker)
        mv = row.get("total_mv", 0) / 100000000 if pd.notna(row.get("total_mv")) else 0
        print(f"  {rank:<4} {nm:<12} {ticker:<8} {target_per_stock/10000:>10.2f} {row.get('close',0):>8.2f} {row.get('pb_ratio',0):>6.2f} {row.get('dv_ttm_ratio',0):>6.2f} {mv:>8.1f} {row['value_score']:>8.4f}")

    results = []
    for rank, (ticker, row) in enumerate(scoring_df.head(50).iterrows(), 1):
        nm = name_map.get(ticker, ticker)
        mv = row.get("total_mv", 0) / 100000000 if pd.notna(row.get("total_mv")) else 0
        results.append({
            "rank": rank, "name": nm, "ticker": ticker,
            "close": row.get("close", 0), "pb_ratio": row.get("pb_ratio", None),
            "turnover_rate": row.get("turnover_rate", None),
            "Momentum_6M": row.get("Momentum_6M", None),
            "dv_ttm_ratio": row.get("dv_ttm_ratio", None),
            "Volatility": row.get("Volatility", None),
            "RSI14": row.get("RSI14", None),
            "total_mv_yi": round(mv, 2),
            "value_score": row["value_score"],
            "in_portfolio": ticker in CURRENT_HOLDINGS,
        })
    pd.DataFrame(results).to_csv("d:/trandingagent/s1_value_ranking.csv", index=False, encoding="utf-8-sig")
    print(f"\n  Full ranking saved to d:/trandingagent/s1_value_ranking.csv")


if __name__ == "__main__":
    main()
