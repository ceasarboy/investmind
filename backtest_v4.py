"""Backtest: v1 vs PlanA vs PlanB vs PlanC
v1: Pure growth, no filter (baseline)
PlanA: Growth Top24 -> remove RSI ob 1-2 days -> Top12
PlanB: Growth Top24 -> re-rank by RSI duration -> Top12
PlanC: v1 selection, RSI ob 1-2 days half position, >=3 days full position
"""
import sys, logging
logging.basicConfig(level=logging.WARNING)
import numpy as np
import pandas as pd

sys.path.insert(0, 'd:/trandingagent/deer-flow/skills/custom/factor-analysis')
from tools.local_data_store import _read_csv, _build_csv_ticker_map

INITIAL_CAPITAL = 300000
START_DATE = "2025-12-01"
END_DATE = "2026-05-01"
COMMISSION_RATE = 0.001
STAMP_TAX_RATE = 0.001
NUM_STOCKS = 12
CANDIDATE_POOL = 24
MIN_DATA_DAYS = 120

GROWTH_CONFIG = {
    "Momentum_5D": {"weight": 0.20, "direction": 1},
    "Momentum_1M": {"weight": 0.25, "direction": 1},
    "Momentum_3M": {"weight": 0.20, "direction": 1},
    "volume_ratio": {"weight": 0.15, "direction": 1},
    "turnover_rate": {"weight": 0.20, "direction": 1},
}


def load_all_stocks(max_stocks=500):
    ticker_map = _build_csv_ticker_map()
    tickers = sorted(ticker_map.keys())[:max_stocks]
    all_data = {}
    for ticker in tickers:
        df = _read_csv(ticker)
        if df.empty or len(df) < MIN_DATA_DAYS:
            continue
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()
        if df.index[-1] >= pd.Timestamp(START_DATE):
            all_data[ticker] = df
    return all_data


def get_trading_fridays(all_data, start, end):
    dates = set()
    for ticker, df in all_data.items():
        mask = (df.index >= pd.Timestamp(start)) & (df.index <= pd.Timestamp(end))
        for d in df.index[mask]:
            if d.weekday() == 4:
                dates.add(d)
    return sorted(dates)


def calc_factors_at_date(df, date):
    ts = pd.Timestamp(date)
    loc = df.index.get_indexer([ts], method="ffill")[0]
    if loc < 60:
        return None
    sub = df.iloc[:loc+1].copy()
    if len(sub) < 60:
        return None

    close = sub["close"]
    vol = sub.get("volume_lots", pd.Series(dtype=float))
    turnover = sub.get("turnover_rate", pd.Series(dtype=float))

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
    return {k: v for k, v in factors.items() if v is not None and pd.notna(v) and np.isfinite(v)}


def _growth_score(factor_data):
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


def select_v1(factor_data):
    scoring_df = _growth_score(factor_data)
    if scoring_df.empty:
        return []
    scoring_df = scoring_df.sort_values("growth_score", ascending=False)
    return [(idx, row.get("close", 0), row["growth_score"]) for idx, row in scoring_df.head(NUM_STOCKS).iterrows()]


def select_plan_a(factor_data):
    scoring_df = _growth_score(factor_data)
    if scoring_df.empty:
        return []
    scoring_df = scoring_df.sort_values("growth_score", ascending=False)
    candidates = scoring_df.head(CANDIDATE_POOL).copy()
    if "RSI_ob_duration" in candidates.columns:
        false_breakout = candidates["RSI_ob_duration"].between(1, 2)
        filtered = candidates[~false_breakout]
        if len(filtered) >= NUM_STOCKS:
            candidates = filtered
        else:
            keep_idx = filtered.index.tolist()
            removed = candidates[false_breakout].sort_values("growth_score", ascending=False)
            for idx in removed.index:
                keep_idx.append(idx)
                if len(keep_idx) >= NUM_STOCKS:
                    break
            candidates = candidates.loc[keep_idx]
    return [(idx, row.get("close", 0), row["growth_score"]) for idx, row in candidates.head(NUM_STOCKS).iterrows()]


def select_plan_b(factor_data):
    scoring_df = _growth_score(factor_data)
    if scoring_df.empty:
        return []
    scoring_df = scoring_df.sort_values("growth_score", ascending=False)
    candidates = scoring_df.head(CANDIDATE_POOL).copy()
    if "RSI_ob_duration" in candidates.columns:
        candidates["rsi_rank_score"] = 0.0
        mask_short = candidates["RSI_ob_duration"].between(1, 2)
        candidates.loc[mask_short, "rsi_rank_score"] = -0.5
        mask_normal = candidates["RSI_ob_duration"] == 0
        candidates.loc[mask_normal, "rsi_rank_score"] = 0.0
        mask_confirmed = candidates["RSI_ob_duration"] >= 3
        candidates.loc[mask_confirmed, "rsi_rank_score"] = 0.3
        mask_strong = candidates["RSI_ob_duration"] >= 6
        candidates.loc[mask_strong, "rsi_rank_score"] = 0.6
        mask_very = candidates["RSI_ob_duration"] >= 10
        candidates.loc[mask_very, "rsi_rank_score"] = 1.0
        candidates["final_score"] = candidates["growth_score"] + candidates["rsi_rank_score"]
        candidates = candidates.sort_values("final_score", ascending=False)
    return [(idx, row.get("close", 0), row.get("final_score", row["growth_score"])) for idx, row in candidates.head(NUM_STOCKS).iterrows()]


def select_plan_c(factor_data):
    scoring_df = _growth_score(factor_data)
    if scoring_df.empty:
        return [], {}
    scoring_df = scoring_df.sort_values("growth_score", ascending=False)
    top = scoring_df.head(NUM_STOCKS)
    tickers = [(idx, row.get("close", 0), row["growth_score"]) for idx, row in top.iterrows()]
    weight_map = {}
    for idx, row in top.iterrows():
        ob_dur = row.get("RSI_ob_duration", 0)
        if pd.notna(ob_dur) and 1 <= ob_dur <= 2:
            weight_map[idx] = 0.5
        else:
            weight_map[idx] = 1.0
    return tickers, weight_map


class Portfolio:
    def __init__(self, name, capital=INITIAL_CAPITAL):
        self.name = name
        self.initial_capital = capital
        self.cash = capital
        self.positions = {}
        self.history = []
        self.trade_log = []
        self.peak_value = capital
        self.max_drawdown = 0

    def get_price(self, all_data, ticker, date):
        df = all_data.get(ticker)
        if df is None:
            return None
        ts = pd.Timestamp(date)
        try:
            if ts in df.index:
                return float(df.loc[ts, "close"])
            loc = df.index.get_indexer([ts], method="ffill")[0]
            if loc >= 0:
                return float(df.iloc[loc]["close"])
        except:
            pass
        return None

    def total_value(self, all_data, date):
        total = self.cash
        for ticker, pos in self.positions.items():
            price = self.get_price(all_data, ticker, date)
            if price and np.isfinite(price):
                total += pos["shares"] * price
        return total

    def rebalance(self, all_data, date, target_tickers, date_label="", weight_map=None):
        current_tickers = set(self.positions.keys())
        target_set = set(t for t, _, _ in target_tickers)
        for ticker in list(current_tickers - target_set):
            price = self.get_price(all_data, ticker, date)
            if price and price > 0:
                shares = self.positions[ticker]["shares"]
                value = shares * price
                cost = value * COMMISSION_RATE + value * STAMP_TAX_RATE
                self.cash += value - cost
                self.trade_log.append({"date": date_label, "ticker": ticker, "action": "SELL", "shares": shares, "price": round(price, 2)})
                del self.positions[ticker]
        current_value = self.total_value(all_data, date)
        if not np.isfinite(current_value) or current_value <= 0:
            return

        if weight_map:
            total_weight = sum(weight_map.get(t, 1.0) for t, _, _ in target_tickers)
            alloc = {}
            for ticker, price, score in target_tickers:
                w = weight_map.get(ticker, 1.0)
                alloc[ticker] = current_value * (w / total_weight)
        else:
            target_value_per_stock = current_value / max(len(target_tickers), 1)
            alloc = {t: target_value_per_stock for t, _, _ in target_tickers}

        for ticker, price, score in target_tickers:
            if ticker in self.positions:
                continue
            if not price or price <= 0 or not np.isfinite(price):
                continue
            target_val = alloc.get(ticker, current_value / max(len(target_tickers), 1))
            shares = int(target_val / price / 100) * 100
            if shares <= 0:
                shares = 100
            cost_val = shares * price
            commission = cost_val * COMMISSION_RATE
            total_cost = cost_val + commission
            if total_cost > self.cash:
                shares = int(self.cash / (price * (1 + COMMISSION_RATE)) / 100) * 100
                if shares <= 0:
                    continue
                cost_val = shares * price
                commission = cost_val * COMMISSION_RATE
                total_cost = cost_val + commission
            self.cash -= total_cost
            self.positions[ticker] = {"shares": shares, "buy_price": price}
            self.trade_log.append({"date": date_label, "ticker": ticker, "action": "BUY", "shares": shares, "price": round(price, 2)})

    def record(self, all_data, date, date_label=""):
        value = self.total_value(all_data, date)
        if not np.isfinite(value) or value <= 0:
            value = self.cash
        if value > self.peak_value:
            self.peak_value = value
        dd = (value - self.peak_value) / self.peak_value * 100
        if dd < self.max_drawdown:
            self.max_drawdown = dd
        self.history.append({
            "date": date_label, "total_value": round(value, 2), "cash": round(self.cash, 2),
            "return_pct": round((value / self.initial_capital - 1) * 100, 2),
            "drawdown_pct": round(dd, 2), "num_positions": len(self.positions),
        })

    def summary(self):
        if not self.history:
            return {}
        final = self.history[-1]
        weekly_returns = []
        for i in range(1, len(self.history)):
            prev_val = self.history[i-1]["total_value"]
            curr_val = self.history[i]["total_value"]
            if prev_val > 0:
                weekly_returns.append(curr_val / prev_val - 1)
        if weekly_returns:
            ann_ret = (1 + np.mean(weekly_returns)) ** 52 - 1
            ann_vol = np.std(weekly_returns) * np.sqrt(52)
            sharpe = ann_ret / ann_vol if ann_vol > 0 else 0
        else:
            ann_ret = ann_vol = sharpe = 0
        total_trades = len(self.trade_log)
        buy_trades = len([t for t in self.trade_log if t["action"] == "BUY"])
        return {
            "strategy": self.name, "final_value": final["total_value"],
            "total_return_pct": final["return_pct"],
            "max_return_pct": round(max(h["return_pct"] for h in self.history), 2),
            "max_drawdown_pct": round(self.max_drawdown, 2),
            "annualized_return": round(ann_ret * 100, 2),
            "annualized_volatility": round(ann_vol * 100, 2),
            "sharpe_ratio": round(sharpe, 2),
            "total_trades": total_trades, "buy_trades": buy_trades,
        }


def run_backtest():
    print("Loading stock data...")
    all_data = load_all_stocks()
    print(f"  Loaded {len(all_data)} stocks")

    fridays = get_trading_fridays(all_data, START_DATE, END_DATE)
    print(f"  Found {len(fridays)} rebalance dates: {fridays[0].strftime('%Y-%m-%d')} to {fridays[-1].strftime('%Y-%m-%d')}")

    strategies = {
        "v1_纯成长": Portfolio("v1_纯成长"),
        "A_过滤假突破": Portfolio("A_过滤假突破"),
        "B_两阶段排序": Portfolio("B_两阶段排序"),
        "C_仓位调节": Portfolio("C_仓位调节"),
    }

    for i, friday in enumerate(fridays):
        date_str = friday.strftime("%Y-%m-%d")
        week_num = i + 1
        print(f"\n  Week {week_num}/{len(fridays)}: {date_str}")

        factor_data = {}
        for ticker in all_data:
            try:
                f = calc_factors_at_date(all_data[ticker], friday)
                if f and len(f) >= 3:
                    factor_data[ticker] = f
            except:
                pass
        print(f"    Factors: {len(factor_data)} stocks")

        if not factor_data:
            for p in strategies.values():
                p.record(all_data, friday, date_str)
            continue

        v1_tickers = select_v1(factor_data)
        strategies["v1_纯成长"].rebalance(all_data, friday, v1_tickers, date_str)

        plan_a_tickers = select_plan_a(factor_data)
        strategies["A_过滤假突破"].rebalance(all_data, friday, plan_a_tickers, date_str)

        plan_b_tickers = select_plan_b(factor_data)
        strategies["B_两阶段排序"].rebalance(all_data, friday, plan_b_tickers, date_str)

        plan_c_tickers, weight_map = select_plan_c(factor_data)
        strategies["C_仓位调节"].rebalance(all_data, friday, plan_c_tickers, date_str, weight_map=weight_map)

        for p in strategies.values():
            p.record(all_data, friday, date_str)

        if week_num % 4 == 0:
            print(f"\n    === 月度复盘 Week {week_num} ===")
            for name, p in strategies.items():
                h = p.history[-1]
                print(f"    {name}: 价值{h['total_value']:.0f} 收益{h['return_pct']:+.2f}% 回撤{h['drawdown_pct']:.2f}%")

    print("\n" + "=" * 80)
    print("  BACKTEST RESULTS: 4 Strategies Comparison")
    print("=" * 80)

    summaries = {}
    for name, p in strategies.items():
        s = p.summary()
        summaries[name] = s
        print(f"\n  {name}:")
        print(f"    最终价值: {s['final_value']:,.0f}")
        print(f"    总收益: {s['total_return_pct']:+.2f}%")
        print(f"    最大收益: {s['max_return_pct']:+.2f}%")
        print(f"    最大回撤: {s['max_drawdown_pct']:.2f}%")
        print(f"    年化收益: {s['annualized_return']:+.2f}%")
        print(f"    年化波动: {s['annualized_volatility']:.2f}%")
        print(f"    Sharpe: {s['sharpe_ratio']:.2f}")
        print(f"    交易次数: {s['total_trades']}")

    print(f"\n{'='*80}")
    print(f"  COMPARISON TABLE")
    print(f"{'='*80}")
    metrics = ["total_return_pct", "max_return_pct", "max_drawdown_pct", "annualized_return", "annualized_volatility", "sharpe_ratio", "total_trades"]
    names = list(strategies.keys())
    col_w = 16
    header = f"  {'Metric':<22}" + "".join(f" {n:<{col_w}}" for n in names)
    print(header)
    print(f"  {'-'*22}" + "".join(f" {'-'*col_w}" for _ in names))
    for key in metrics:
        row = f"  {key:<22}"
        for n in names:
            row += f" {summaries[n][key]:<{col_w}.2f}"
        print(row)

    print(f"\n{'='*80}")
    print(f"  RANKING by Sharpe Ratio")
    print(f"{'='*80}")
    ranked = sorted(summaries.items(), key=lambda x: x[1]["sharpe_ratio"], reverse=True)
    for rank, (name, s) in enumerate(ranked, 1):
        marker = " <-- WINNER" if rank == 1 else ""
        print(f"  #{rank} {name}: Sharpe={s['sharpe_ratio']:.2f} Return={s['total_return_pct']:+.2f}% MDD={s['max_drawdown_pct']:.2f}%{marker}")

    for name, p in strategies.items():
        safe_name = name.replace(">=", "ge").replace(">", "gt").replace("<=", "le").replace("<", "lt")
        pd.DataFrame(p.history).to_csv(f"d:/trandingagent/backtest_v4_{safe_name}.csv", index=False, encoding="utf-8-sig")

    comparison_rows = []
    for name in names:
        s = summaries[name]
        s["strategy"] = name
        comparison_rows.append(s)
    pd.DataFrame(comparison_rows).to_csv("d:/trandingagent/backtest_v4_summary.csv", index=False, encoding="utf-8-sig")

    print(f"\n  CSV files saved to d:/trandingagent/backtest_v4_*.csv")


if __name__ == "__main__":
    run_backtest()
