"""Holdings Analysis using Plan A (Growth + RSI False Breakout Filter)
Analyzes current 9-stock portfolio (38万) and gives adjustment recommendations.
"""
import sys, logging
logging.basicConfig(level=logging.WARNING)
import numpy as np
import pandas as pd

sys.path.insert(0, 'd:/trandingagent/deer-flow/skills/custom/factor-analysis')
from tools.local_data_store import _read_csv, _build_csv_ticker_map

GROWTH_CONFIG = {
    "Momentum_5D": {"weight": 0.20, "direction": 1},
    "Momentum_1M": {"weight": 0.25, "direction": 1},
    "Momentum_3M": {"weight": 0.20, "direction": 1},
    "volume_ratio": {"weight": 0.15, "direction": 1},
    "turnover_rate": {"weight": 0.20, "direction": 1},
}

HOLDINGS = {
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

TOTAL_CAPITAL = 380000
NUM_STOCKS = 12
CANDIDATE_POOL = 24
MIN_DATA_DAYS = 120


def calc_factors(df):
    if df.empty or len(df) < MIN_DATA_DAYS:
        return None
    close = df["close"]
    vol = df.get("volume_lots", pd.Series(dtype=float))
    turnover = df.get("turnover_rate", pd.Series(dtype=float))

    factors = {}
    if len(close) >= 6 and close.iloc[-6] > 0:
        factors["Momentum_5D"] = (close.iloc[-1] / close.iloc[-6] - 1) * 100
    if len(close) >= 23 and close.iloc[-23] > 0:
        factors["Momentum_1M"] = (close.iloc[-1] / close.iloc[-23] - 1) * 100
    if len(close) >= 67 and close.iloc[-67] > 0:
        factors["Momentum_3M"] = (close.iloc[-1] / close.iloc[-67] - 1) * 100

    if len(close) >= 15:
        delta = close.diff()
        gain = delta.clip(lower=0).rolling(14).mean()
        loss = (-delta.clip(upper=0)).rolling(14).mean()
        rs = gain / (loss + 1e-10)
        rsi = 100 - (100 / (1 + rs))
        if pd.notna(rsi.iloc[-1]):
            factors["RSI14"] = float(rsi.iloc[-1])
        rsi_over70 = rsi > 70
        ob_duration = 0
        for j in range(len(rsi_over70) - 1, -1, -1):
            if rsi_over70.iloc[j]:
                ob_duration += 1
            else:
                break
        factors["RSI_ob_duration"] = ob_duration

    if len(close) >= 21:
        ret = close.pct_change(fill_method=None).dropna()
        if len(ret) >= 20:
            factors["Volatility"] = float(ret.iloc[-20:].std() * np.sqrt(252) * 100)

    if len(close) >= 2:
        factors["last_chg"] = float((close.iloc[-1] / close.iloc[-2] - 1) * 100)

    if turnover is not None and len(turnover) > 0 and pd.notna(turnover.iloc[-1]):
        factors["turnover_rate"] = float(turnover.iloc[-1])
    if vol is not None and len(vol) >= 6:
        avg5 = vol.iloc[-6:-1].mean()
        if avg5 > 0 and pd.notna(vol.iloc[-1]):
            factors["volume_ratio"] = float(vol.iloc[-1] / avg5)

    factors["close"] = float(close.iloc[-1])
    factors["name"] = df.iloc[-1].get("name", "")
    result = {}
    for k, v in factors.items():
        if v is None or not pd.notna(v):
            continue
        if isinstance(v, str):
            result[k] = v
        elif np.isfinite(v):
            result[k] = v
    return result or None


def growth_score(factor_data):
    df = pd.DataFrame(factor_data).T
    if df.empty:
        return pd.DataFrame()
    available = [c for c in GROWTH_CONFIG.keys() if c in df.columns]
    if len(available) < 2:
        return pd.DataFrame()
    valid_mask = df[available].notna().sum(axis=1) >= 2
    scoring_df = df[valid_mask].copy()
    for col in available:
        cfg = GROWTH_CONFIG[col]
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
        scoring_df["growth_score"] = scoring_df[score_cols].sum(axis=1)
    return scoring_df


def plan_a_filter(scoring_df, pool_size=CANDIDATE_POOL, top_n=NUM_STOCKS):
    candidates = scoring_df.sort_values("growth_score", ascending=False).head(pool_size).copy()
    if "RSI_ob_duration" in candidates.columns:
        false_breakout = candidates["RSI_ob_duration"].between(1, 2)
        filtered = candidates[~false_breakout]
        if len(filtered) >= top_n:
            candidates = filtered
        else:
            keep_idx = filtered.index.tolist()
            removed = candidates[false_breakout].sort_values("growth_score", ascending=False)
            for idx in removed.index:
                keep_idx.append(idx)
                if len(keep_idx) >= top_n:
                    break
            candidates = candidates.loc[keep_idx]
    return candidates.head(top_n)


def main():
    print("=" * 80)
    print("  持仓分析 - 方案A（成长因子 + RSI假突破过滤）")
    print("=" * 80)

    all_factor_data = {}
    ticker_map = _build_csv_ticker_map()
    priority_tickers = [t for t in HOLDINGS.keys() if t in ticker_map]
    other_tickers = sorted([t for t in ticker_map.keys() if t not in HOLDINGS])[:500]
    tickers = priority_tickers + other_tickers
    loaded = 0
    for ticker in tickers:
        df = _read_csv(ticker)
        if df.empty or len(df) < MIN_DATA_DAYS:
            continue
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()
        f = calc_factors(df)
        if f and len(f) >= 3:
            all_factor_data[ticker] = f
            loaded += 1
    print(f"\n  已加载 {loaded} 只股票因子数据")

    print(f"\n{'='*80}")
    print(f"  一、当前持仓分析（9只股票，总资产{TOTAL_CAPITAL/10000:.0f}万）")
    print(f"{'='*80}")

    holdings_data = {}
    for ticker, info in HOLDINGS.items():
        if ticker in all_factor_data:
            holdings_data[ticker] = all_factor_data[ticker]
        else:
            df = _read_csv(ticker)
            if not df.empty:
                df["date"] = pd.to_datetime(df["date"])
                df = df.set_index("date").sort_index()
                f = calc_factors(df)
                if f:
                    holdings_data[ticker] = f

    holdings_df = pd.DataFrame(holdings_data).T
    print(f"\n  {'股票':<12} {'名称':<10} {'持仓(万)':<10} {'占比':<8} {'成长分':<8} {'RSI14':<8} {'超买天数':<8} {'状态'}")
    print(f"  {'-'*12} {'-'*10} {'-'*10} {'-'*8} {'-'*8} {'-'*8} {'-'*8} {'-'*8}")

    for ticker, info in HOLDINGS.items():
        if ticker in holdings_df.index:
            row = holdings_df.loc[ticker]
            name = info["name"]
            value = info["value"]
            pct = value / TOTAL_CAPITAL * 100
            score = row.get("growth_score", None)
            rsi = row.get("RSI14", None)
            ob_dur = row.get("RSI_ob_duration", 0)

            if pd.notna(ob_dur) and 1 <= ob_dur <= 2:
                status = "⚠️ 假突破"
            elif pd.notna(ob_dur) and ob_dur >= 3:
                status = "✅ 确认强势"
            elif pd.notna(rsi) and rsi > 85:
                status = "🔴 极度超买"
            elif pd.notna(rsi) and rsi < 30:
                status = "🟢 超卖"
            else:
                status = "➡️ 正常"

            score_str = f"{score:.3f}" if pd.notna(score) else "N/A"
            rsi_str = f"{rsi:.1f}" if pd.notna(rsi) else "N/A"
            ob_str = f"{int(ob_dur)}" if pd.notna(ob_dur) else "0"

            print(f"  {ticker:<12} {name:<10} {value/10000:<10.1f} {pct:<8.1f} {score_str:<8} {rsi_str:<8} {ob_str:<8} {status}")
        else:
            print(f"  {ticker:<12} {info['name']:<10} {info['value']/10000:<10.1f} {info['value']/TOTAL_CAPITAL*100:<8.1f} {'N/A':<8} {'N/A':<8} {'N/A':<8} ❌ 无数据")

    scoring_df = growth_score(all_factor_data)
    if scoring_df.empty:
        print("\n  无法计算成长因子评分")
        return

    holdings_rank = {}
    for ticker in HOLDINGS:
        if ticker in scoring_df.index:
            rank = (scoring_df["growth_score"] > scoring_df.loc[ticker, "growth_score"]).sum() + 1
            holdings_rank[ticker] = rank

    print(f"\n  持仓成长因子排名（共{len(scoring_df)}只股票）：")
    for ticker, rank in sorted(holdings_rank.items(), key=lambda x: x[1]):
        name = HOLDINGS[ticker]["name"]
        score = scoring_df.loc[ticker, "growth_score"]
        print(f"    #{rank:>3d} {ticker} {name:<10} 成长分={score:.3f}")

    print(f"\n{'='*80}")
    print(f"  二、方案A推荐持仓（成长Top{CANDIDATE_POOL}→过滤RSI假突破→Top{NUM_STOCKS}）")
    print(f"{'='*80}")

    plan_a = plan_a_filter(scoring_df)
    print(f"\n  {'排名':<6} {'代码':<12} {'名称':<10} {'成长分':<8} {'RSI14':<8} {'超买天数':<8} {'收盘价':<10} {'状态'}")
    print(f"  {'-'*6} {'-'*12} {'-'*10} {'-'*8} {'-'*8} {'-'*8} {'-'*10} {'-'*8}")

    for rank, (ticker, row) in enumerate(plan_a.iterrows(), 1):
        name = row.get("name", "")
        score = row.get("growth_score", 0)
        rsi = row.get("RSI14", None)
        ob_dur = row.get("RSI_ob_duration", 0)
        close = row.get("close", 0)

        if pd.notna(ob_dur) and 1 <= ob_dur <= 2:
            status = "⚠️ 假突破"
        elif pd.notna(ob_dur) and ob_dur >= 3:
            status = "✅ 确认强势"
        else:
            status = "➡️ 正常"

        rsi_str = f"{rsi:.1f}" if pd.notna(rsi) else "N/A"
        ob_str = f"{int(ob_dur)}" if pd.notna(ob_dur) else "0"
        print(f"  {rank:<6} {ticker:<12} {name:<10} {score:<8.3f} {rsi_str:<8} {ob_str:<8} {close:<10.2f} {status}")

    print(f"\n{'='*80}")
    print(f"  三、调仓建议")
    print(f"{'='*80}")

    plan_a_tickers = set(plan_a.index)
    current_tickers = set(HOLDINGS.keys())

    keep = current_tickers & plan_a_tickers
    sell = current_tickers - plan_a_tickers
    buy = plan_a_tickers - current_tickers

    print(f"\n  📌 保留（当前持仓且在方案A推荐中）：")
    for ticker in sorted(keep):
        name = HOLDINGS[ticker]["name"]
        value = HOLDINGS[ticker]["value"]
        score = scoring_df.loc[ticker, "growth_score"] if ticker in scoring_df.index else 0
        ob_dur = scoring_df.loc[ticker, "RSI_ob_duration"] if ticker in scoring_df.index else 0
        ob_str = f"RSI超买{int(ob_dur)}天" if pd.notna(ob_dur) and ob_dur > 0 else "RSI正常"
        print(f"    ✅ {ticker} {name:<10} 当前持仓{value/10000:.1f}万 成长分={score:.3f} {ob_str}")

    print(f"\n  📌 建议卖出（当前持仓不在方案A推荐中）：")
    sell_value = 0
    for ticker in sorted(sell):
        name = HOLDINGS[ticker]["name"]
        value = HOLDINGS[ticker]["value"]
        sell_value += value
        if ticker in scoring_df.index:
            rank = holdings_rank.get(ticker, 999)
            score = scoring_df.loc[ticker, "growth_score"]
            ob_dur = scoring_df.loc[ticker, "RSI_ob_duration"]
            reason = ""
            if pd.notna(ob_dur) and 1 <= ob_dur <= 2:
                reason = f"RSI超买仅{int(ob_dur)}天(假突破)"
            elif rank > CANDIDATE_POOL:
                reason = f"成长排名#{rank}(>{CANDIDATE_POOL})"
            else:
                reason = f"成长排名#{rank}"
            print(f"    🔴 {ticker} {name:<10} 当前持仓{value/10000:.1f}万 成长分={score:.3f} 原因:{reason}")
        else:
            print(f"    🔴 {ticker} {name:<10} 当前持仓{value/10000:.1f}万 原因:无因子数据")

    print(f"\n  📌 建议买入（方案A推荐但当前未持有）：")
    for ticker in sorted(buy):
        row = plan_a.loc[ticker]
        name = row.get("name", "")
        score = row.get("growth_score", 0)
        rsi = row.get("RSI14", None)
        ob_dur = row.get("RSI_ob_duration", 0)
        close = row.get("close", 0)
        ob_str = f"RSI超买{int(ob_dur)}天(确认强势)" if pd.notna(ob_dur) and ob_dur >= 3 else "RSI正常"
        rsi_str = f"RSI={rsi:.1f}" if pd.notna(rsi) else ""
        print(f"    🟢 {ticker} {name:<10} 成长分={score:.3f} 收盘={close:.2f} {ob_str} {rsi_str}")

    target_per_stock = TOTAL_CAPITAL / NUM_STOCKS
    print(f"\n  📌 目标仓位配置（{NUM_STOCKS}只等权，每只{target_per_stock/10000:.2f}万）：")
    print(f"\n  {'代码':<12} {'名称':<10} {'当前(万)':<10} {'目标(万)':<10} {'调仓(万)':<10} {'操作'}")
    print(f"  {'-'*12} {'-'*10} {'-'*10} {'-'*10} {'-'*10} {'-'*10}")

    for ticker in sorted(keep):
        name = HOLDINGS[ticker]["name"]
        current = HOLDINGS[ticker]["value"]
        diff = target_per_stock - current
        action = "加仓" if diff > 0 else "减仓"
        if abs(diff) < 5000:
            action = "持有"
        print(f"  {ticker:<12} {name:<10} {current/10000:<10.2f} {target_per_stock/10000:<10.2f} {diff/10000:<+10.2f} {action}")

    for ticker in sorted(sell):
        name = HOLDINGS[ticker]["name"]
        current = HOLDINGS[ticker]["value"]
        print(f"  {ticker:<12} {name:<10} {current/10000:<10.2f} {0:<10.2f} {-current/10000:<+10.2f} 清仓")

    for ticker in sorted(buy):
        row = plan_a.loc[ticker]
        name = row.get("name", "")
        print(f"  {ticker:<12} {name:<10} {0:<10.2f} {target_per_stock/10000:<10.2f} {target_per_stock/10000:<+10.2f} 新买入")

    print(f"\n  📊 调仓汇总：")
    print(f"    保留: {len(keep)}只")
    print(f"    卖出: {len(sell)}只 (释放{sell_value/10000:.1f}万)")
    print(f"    买入: {len(buy)}只 (需{len(buy)*target_per_stock/10000:.1f}万)")
    print(f"    调仓幅度: {(len(sell)+len(buy))}/{NUM_STOCKS} = {(len(sell)+len(buy))/NUM_STOCKS*100:.0f}%")

    result_rows = []
    for ticker in sorted(keep | sell):
        name = HOLDINGS[ticker]["name"]
        current = HOLDINGS[ticker]["value"]
        target = target_per_stock if ticker in keep else 0
        diff = target - current
        action = "HOLD" if abs(diff) < 5000 else ("ADD" if diff > 0 else "REDUCE")
        if ticker in sell:
            action = "SELL"
        result_rows.append({
            "ticker": ticker, "name": name, "current_wan": round(current/10000, 2),
            "target_wan": round(target/10000, 2), "diff_wan": round(diff/10000, 2), "action": action,
            "growth_score": round(scoring_df.loc[ticker, "growth_score"], 3) if ticker in scoring_df.index else None,
            "RSI14": round(scoring_df.loc[ticker, "RSI14"], 1) if ticker in scoring_df.index and pd.notna(scoring_df.loc[ticker, "RSI14"]) else None,
            "RSI_ob_duration": int(scoring_df.loc[ticker, "RSI_ob_duration"]) if ticker in scoring_df.index and pd.notna(scoring_df.loc[ticker, "RSI_ob_duration"]) else 0,
        })
    for ticker in sorted(buy):
        row = plan_a.loc[ticker]
        name = row.get("name", "")
        result_rows.append({
            "ticker": ticker, "name": name, "current_wan": 0,
            "target_wan": round(target_per_stock/10000, 2), "diff_wan": round(target_per_stock/10000, 2), "action": "BUY",
            "growth_score": round(row.get("growth_score", 0), 3),
            "RSI14": round(row["RSI14"], 1) if "RSI14" in row and pd.notna(row["RSI14"]) else None,
            "RSI_ob_duration": int(row["RSI_ob_duration"]) if "RSI_ob_duration" in row and pd.notna(row["RSI_ob_duration"]) else 0,
        })
    pd.DataFrame(result_rows).to_csv("d:/trandingagent/holdings_plan_a_recommendation.csv", index=False, encoding="utf-8-sig")
    print(f"\n  调仓建议已保存: d:/trandingagent/holdings_plan_a_recommendation.csv")


if __name__ == "__main__":
    main()
