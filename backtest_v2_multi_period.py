"""Multi-Period Backtest v2: v1 vs PlanA vs PlanB vs PlanC + Index Benchmark
- Full stock pool (all CSV stocks)
- Proper weekly rebalancing (adjust positions for kept stocks)
- 4 time periods
- Index benchmark (上证指数)
- Weekly return tracking
"""
import sys, logging
logging.basicConfig(level=logging.WARNING)
import numpy as np
import pandas as pd
from collections import OrderedDict

sys.path.insert(0, 'd:/trandingagent/deer-flow/skills/custom/factor-analysis')
from tools.local_data_store import _read_csv, _build_csv_ticker_map

INITIAL_CAPITAL = 300000
COMMISSION_RATE = 0.001
STAMP_TAX_RATE = 0.001
NUM_STOCKS = 12
CANDIDATE_POOL = 24
MIN_DATA_DAYS = 120

PERIODS = [
    ("P1_2024H2", "2024-05-01", "2024-12-01"),
    ("P2_2024H2to2025H1", "2024-11-01", "2025-05-01"),
    ("P3_2025H1", "2025-05-01", "2025-12-01"),
    ("P4_2025H2to2026H1", "2025-12-01", "2026-05-01"),
]

GROWTH_CONFIG = {
    "Momentum_5D": {"weight": 0.20, "direction": 1},
    "Momentum_1M": {"weight": 0.25, "direction": 1},
    "Momentum_3M": {"weight": 0.20, "direction": 1},
    "volume_ratio": {"weight": 0.15, "direction": 1},
    "turnover_rate": {"weight": 0.20, "direction": 1},
}


def load_all_stocks():
    ticker_map = _build_csv_ticker_map()
    all_data = {}
    for ticker in ticker_map:
        df = _read_csv(ticker)
        if df.empty or len(df) < MIN_DATA_DAYS:
            continue
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()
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

        target_set = set(t for t, _, _ in target_tickers)
        for ticker in list(self.positions.keys()):
            if ticker not in target_set:
                price = self.get_price(all_data, ticker, date)
                if price and price > 0:
                    shares = self.positions[ticker]["shares"]
                    value = shares * price
                    cost = value * COMMISSION_RATE + value * STAMP_TAX_RATE
                    self.cash += value - cost
                    self.trade_log.append({"date": date_label, "ticker": ticker, "action": "SELL", "shares": shares, "price": round(price, 2)})
                del self.positions[ticker]
            else:
                price = self.get_price(all_data, ticker, date)
                if price and price > 0:
                    current_pos_value = self.positions[ticker]["shares"] * price
                    target_val = alloc.get(ticker, current_value / max(len(target_tickers), 1))
                    diff_value = target_val - current_pos_value
                    if abs(diff_value) > current_value * 0.05:
                        if diff_value > 0:
                            buy_shares = int(diff_value / price / 100) * 100
                            if buy_shares > 0:
                                cost_val = buy_shares * price
                                commission = cost_val * COMMISSION_RATE
                                total_cost = cost_val + commission
                                if total_cost <= self.cash:
                                    self.cash -= total_cost
                                    self.positions[ticker]["shares"] += buy_shares
                                    self.trade_log.append({"date": date_label, "ticker": ticker, "action": "BUY", "shares": buy_shares, "price": round(price, 2)})
                        else:
                            sell_shares = int(abs(diff_value) / price / 100) * 100
                            if sell_shares > 0 and sell_shares <= self.positions[ticker]["shares"]:
                                sell_value = sell_shares * price
                                cost = sell_value * COMMISSION_RATE + sell_value * STAMP_TAX_RATE
                                self.cash += sell_value - cost
                                self.positions[ticker]["shares"] -= sell_shares
                                self.trade_log.append({"date": date_label, "ticker": ticker, "action": "SELL", "shares": sell_shares, "price": round(price, 2)})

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
        weekly_ret = 0.0
        if self.history:
            prev_val = self.history[-1]["total_value"]
            if prev_val > 0:
                weekly_ret = (value / prev_val - 1) * 100
        self.history.append({
            "date": date_label, "total_value": round(value, 2), "cash": round(self.cash, 2),
            "return_pct": round((value / self.initial_capital - 1) * 100, 2),
            "drawdown_pct": round(dd, 2), "num_positions": len(self.positions),
            "weekly_return_pct": round(weekly_ret, 2),
        })

    def summary(self):
        if not self.history:
            return {}
        final = self.history[-1]
        weekly_returns = [h["weekly_return_pct"] for h in self.history[1:]]
        if weekly_returns:
            ann_ret = (1 + np.mean(weekly_returns)/100) ** 52 - 1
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
            "avg_weekly_return": round(np.mean(weekly_returns), 2) if weekly_returns else 0,
            "win_weeks": sum(1 for r in weekly_returns if r > 0),
            "total_weeks": len(weekly_returns),
        }


class IndexBenchmark:
    def __init__(self, name, index_df, capital=INITIAL_CAPITAL):
        self.name = name
        self.initial_capital = capital
        self.index_df = index_df
        self.history = []
        self.peak_value = capital
        self.max_drawdown = 0

    def get_index_value(self, date):
        ts = pd.Timestamp(date)
        try:
            if ts in self.index_df.index:
                return float(self.index_df.loc[ts, "close"])
            loc = self.index_df.index.get_indexer([ts], method="ffill")[0]
            if loc >= 0:
                return float(self.index_df.iloc[loc]["close"])
        except:
            pass
        return None

    def record(self, date, date_label=""):
        idx_val = self.get_index_value(date)
        if idx_val is None:
            return
        if not self.history:
            self.first_index = idx_val
        value = self.initial_capital * (idx_val / self.first_index)
        if value > self.peak_value:
            self.peak_value = value
        dd = (value - self.peak_value) / self.peak_value * 100
        if dd < self.max_drawdown:
            self.max_drawdown = dd
        weekly_ret = 0.0
        if self.history:
            prev_val = self.history[-1]["total_value"]
            if prev_val > 0:
                weekly_ret = (value / prev_val - 1) * 100
        self.history.append({
            "date": date_label, "total_value": round(value, 2),
            "return_pct": round((value / self.initial_capital - 1) * 100, 2),
            "drawdown_pct": round(dd, 2),
            "weekly_return_pct": round(weekly_ret, 2),
        })

    def summary(self):
        if not self.history:
            return {}
        final = self.history[-1]
        weekly_returns = [h["weekly_return_pct"] for h in self.history[1:]]
        if weekly_returns:
            ann_ret = (1 + np.mean(weekly_returns)/100) ** 52 - 1
            ann_vol = np.std(weekly_returns) * np.sqrt(52)
            sharpe = ann_ret / ann_vol if ann_vol > 0 else 0
        else:
            ann_ret = ann_vol = sharpe = 0
        return {
            "strategy": self.name, "final_value": final["total_value"],
            "total_return_pct": final["return_pct"],
            "max_return_pct": round(max(h["return_pct"] for h in self.history), 2),
            "max_drawdown_pct": round(self.max_drawdown, 2),
            "annualized_return": round(ann_ret * 100, 2),
            "annualized_volatility": round(ann_vol * 100, 2),
            "sharpe_ratio": round(sharpe, 2),
            "total_trades": 0, "buy_trades": 0,
            "avg_weekly_return": round(np.mean(weekly_returns), 2) if weekly_returns else 0,
            "win_weeks": sum(1 for r in weekly_returns if r > 0),
            "total_weeks": len(weekly_returns),
        }


def run_period(all_data, index_df, period_name, start_date, end_date):
    fridays = get_trading_fridays(all_data, start_date, end_date)
    if not fridays:
        print(f"\n  [{period_name}] No trading fridays found, skipping")
        return {}

    print(f"\n  [{period_name}] {start_date} to {end_date}, {len(fridays)} weeks")

    strategies = OrderedDict([
        ("v1_纯成长", Portfolio(f"{period_name}_v1", INITIAL_CAPITAL)),
        ("A_过滤假突破", Portfolio(f"{period_name}_A", INITIAL_CAPITAL)),
        ("B_两阶段排序", Portfolio(f"{period_name}_B", INITIAL_CAPITAL)),
        ("C_仓位调节", Portfolio(f"{period_name}_C", INITIAL_CAPITAL)),
    ])

    if index_df is not None and not index_df.empty:
        benchmark = IndexBenchmark("上证指数", index_df, INITIAL_CAPITAL)
    else:
        benchmark = None

    for i, friday in enumerate(fridays):
        date_str = friday.strftime("%Y-%m-%d")
        week_num = i + 1

        factor_data = {}
        for ticker in all_data:
            try:
                f = calc_factors_at_date(all_data[ticker], friday)
                if f and len(f) >= 3:
                    factor_data[ticker] = f
            except:
                pass

        if not factor_data:
            for p in strategies.values():
                p.record(all_data, friday, date_str)
            if benchmark:
                benchmark.record(friday, date_str)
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
        if benchmark:
            benchmark.record(friday, date_str)

        if week_num % 8 == 0:
            h = strategies["v1_纯成长"].history[-1]
            b_h = benchmark.history[-1] if benchmark else None
            b_str = f" 指数={b_h['return_pct']:+.2f}%" if b_h else ""
            print(f"    Week {week_num}/{len(fridays)}: v1={h['return_pct']:+.2f}%{b_str}")

    results = {}
    for name, p in strategies.items():
        s = p.summary()
        s["period"] = period_name
        s["strategy"] = name
        results[name] = s

    if benchmark:
        s = benchmark.summary()
        s["period"] = period_name
        results["上证指数"] = s

    print(f"\n  [{period_name}] Results:")
    for name, s in results.items():
        print(f"    {name}: Return={s['total_return_pct']:+.2f}% MDD={s['max_drawdown_pct']:.2f}% Sharpe={s['sharpe_ratio']:.2f} WinWeeks={s.get('win_weeks',0)}/{s.get('total_weeks',0)}")

    print(f"\n  [{period_name}] Weekly Returns:")
    all_weekly = {}
    for name, p in strategies.items():
        all_weekly[name] = [h["weekly_return_pct"] for h in p.history[1:]]
    if benchmark:
        all_weekly["上证指数"] = [h["weekly_return_pct"] for h in benchmark.history[1:]]

    header = f"  {'Week':<6} {'Date':<12}"
    for name in all_weekly:
        header += f" {name:<14}"
    print(header)
    print(f"  {'-'*6} {'-'*12}" + "".join(f" {'-'*14}" for _ in all_weekly))

    max_weeks = max(len(v) for v in all_weekly.values())
    dates_list = [h["date"] for h in list(strategies.values())[0].history[1:]]
    for w in range(max_weeks):
        line = f"  {w+1:<6}"
        line += f" {dates_list[w] if w < len(dates_list) else 'N/A':<12}"
        for name in all_weekly:
            val = all_weekly[name][w] if w < len(all_weekly[name]) else None
            line += f" {val:+.2f}%        " if val is not None else f" {'N/A':<14}"
        print(line)

    weekly_rows = []
    for w in range(max_weeks):
        row = {"week": w+1, "date": dates_list[w] if w < len(dates_list) else ""}
        for name, vals in all_weekly.items():
            row[name] = vals[w] if w < len(vals) else None
        weekly_rows.append(row)
    pd.DataFrame(weekly_rows).to_csv(f"d:/trandingagent/backtest_v2_{period_name}_weekly.csv", index=False, encoding="utf-8-sig")

    return results


def main():
    print("Loading stock data...")
    all_data = load_all_stocks()
    print(f"  Loaded {len(all_data)} stocks")

    index_df = _read_csv("000001")
    if not index_df.empty:
        index_df["date"] = pd.to_datetime(index_df["date"])
        index_df = index_df.set_index("date").sort_index()
        print(f"  Loaded index: 上证指数")
    else:
        print(f"  WARNING: 上证指数 not found, no benchmark")

    all_results = []
    for period_name, start, end in PERIODS:
        results = run_period(all_data, index_df, period_name, start, end)
        if results:
            all_results.extend(results.values())

    print(f"\n{'='*100}")
    print(f"  MULTI-PERIOD COMPARISON SUMMARY")
    print(f"{'='*100}")

    if not all_results:
        print("  No results to display")
        return

    df = pd.DataFrame(all_results)

    metrics = ["total_return_pct", "max_drawdown_pct", "sharpe_ratio", "avg_weekly_return", "win_weeks", "total_weeks"]
    strategies = ["v1_纯成长", "A_过滤假突破", "B_两阶段排序", "C_仓位调节", "上证指数"]

    for period_name, _, _ in PERIODS:
        period_df = df[df["period"] == period_name]
        if period_df.empty:
            continue
        print(f"\n  [{period_name}]")
        header = f"  {'Strategy':<16}" + "".join(f" {m:<18}" for m in metrics)
        print(header)
        print(f"  {'-'*16}" + "".join(f" {'-'*18}" for _ in metrics))
        for strat in strategies:
            row = period_df[period_df["strategy"] == strat]
            if row.empty:
                continue
            row = row.iloc[0]
            line = f"  {strat:<16}"
            for m in metrics:
                v = row[m]
                if m in ("win_weeks", "total_weeks"):
                    line += f" {int(v):<18}"
                else:
                    line += f" {v:<18.2f}"
            print(line)

    print(f"\n{'='*100}")
    print(f"  AGGREGATE RANKING (across all periods)")
    print(f"{'='*100}")

    strat_metrics = {}
    for strat in strategies:
        strat_df = df[df["strategy"] == strat]
        if strat_df.empty:
            continue
        strat_metrics[strat] = {
            "avg_sharpe": strat_df["sharpe_ratio"].mean(),
            "avg_return": strat_df["total_return_pct"].mean(),
            "avg_mdd": strat_df["max_drawdown_pct"].mean(),
            "avg_weekly": strat_df["avg_weekly_return"].mean(),
            "total_win_weeks": strat_df["win_weeks"].sum(),
            "total_weeks": strat_df["total_weeks"].sum(),
        }

    ranked = sorted(strat_metrics.items(), key=lambda x: x[1]["avg_sharpe"], reverse=True)
    print(f"\n  {'Rank':<6} {'Strategy':<16} {'AvgSharpe':<12} {'AvgReturn':<12} {'AvgMDD':<12} {'WinRate':<12}")
    print(f"  {'-'*6} {'-'*16} {'-'*12} {'-'*12} {'-'*12} {'-'*12}")
    for rank, (strat, m) in enumerate(ranked, 1):
        win_rate = m["total_win_weeks"] / m["total_weeks"] * 100 if m["total_weeks"] > 0 else 0
        marker = " <-- BEST" if rank == 1 else ""
        print(f"  #{rank:<5} {strat:<16} {m['avg_sharpe']:<12.2f} {m['avg_return']:<+12.2f} {m['avg_mdd']:<12.2f} {win_rate:<12.1f}{marker}")

    print(f"\n{'='*100}")
    print(f"  PERIOD WINNERS (best Sharpe in each period)")
    print(f"{'='*100}")
    for period_name, _, _ in PERIODS:
        period_df = df[df["period"] == period_name]
        if period_df.empty:
            continue
        best = period_df.loc[period_df["sharpe_ratio"].idxmax()]
        print(f"  {period_name}: {best['strategy']} (Sharpe={best['sharpe_ratio']:.2f}, Return={best['total_return_pct']:+.2f}%)")

    print(f"\n{'='*100}")
    print(f"  KEY PATTERNS")
    print(f"{'='*100}")

    for strat in strategies[:4]:
        strat_df = df[df["strategy"] == strat]
        if strat_df.empty:
            continue
        returns = strat_df["total_return_pct"].tolist()
        periods_list = strat_df["period"].tolist()
        idx_returns = df[df["strategy"] == "上证指数"].set_index("period")["total_return_pct"]
        print(f"\n  {strat}:")
        for i, (p, r) in enumerate(zip(periods_list, returns)):
            idx_r = idx_returns.get(p, 0)
            excess = r - idx_r
            print(f"    {p}: {r:+.2f}% (指数{idx_r:+.2f}%, 超额{excess:+.2f}%)")

    df.to_csv("d:/trandingagent/backtest_v2_multi_period_results.csv", index=False, encoding="utf-8-sig")
    print(f"\n  Results saved to d:/trandingagent/backtest_v2_*.csv")


if __name__ == "__main__":
    main()
