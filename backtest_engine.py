"""
Multi-Factor Portfolio Backtest Engine v2
Period: 2025-12-01 to 2026-05-01
Capital: 300,000 RMB each strategy
Rebalance: Weekly (every Friday)
Strategies: 6 factor combinations in parallel
"""
import sys, os, json, logging
logging.basicConfig(level=logging.WARNING)

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict

sys.path.insert(0, 'd:/trandingagent/deer-flow/skills/custom/factor-analysis')
from tools.local_data_store import (
    _read_csv, _build_csv_ticker_map, classify_industry, classify_sector,
    industry_neutralize, VALUE_TRACK_CONFIG, GROWTH_TRACK_CONFIG, MULTIFACTOR_CONFIG,
)

STOCKS_DIR = Path("d:/trandingagent/stocks")
INITIAL_CAPITAL = 300000
START_DATE = "2025-12-01"
END_DATE = "2026-05-01"
COMMISSION_RATE = 0.001
STAMP_TAX_RATE = 0.001
STOCKS_PER_LEG = 8
MIN_DATA_DAYS = 120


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
    if ts not in df.index:
        loc = df.index.get_indexer([ts], method="ffill")[0]
        if loc < 0:
            return None
    else:
        loc = df.index.get_loc(ts)

    if loc < 60:
        return None

    sub = df.iloc[:loc+1].copy()
    if len(sub) < 60:
        return None

    close = sub["close"]
    vol = sub.get("volume_lots", pd.Series(dtype=float))
    turnover = sub.get("turnover_rate", pd.Series(dtype=float))
    pe = sub.get("pe_ratio", pd.Series(dtype=float))
    pe_ttm = sub.get("pe_ttm", pd.Series(dtype=float))
    pb = sub.get("pb_ratio", pd.Series(dtype=float))
    ps = sub.get("ps_ratio", pd.Series(dtype=float))
    ps_ttm = sub.get("ps_ttm", pd.Series(dtype=float))
    div = sub.get("dividend_yield", pd.Series(dtype=float))
    div_ttm = sub.get("dividend_yield_ttm", pd.Series(dtype=float))

    factors = {}

    if len(close) >= 6 and close.iloc[-6] > 0:
        factors["Momentum_5D"] = (close.iloc[-1] / close.iloc[-6] - 1) * 100
    if len(close) >= 23 and close.iloc[-23] > 0:
        factors["Momentum_1M"] = (close.iloc[-1] / close.iloc[-23] - 1) * 100
    if len(close) >= 67 and close.iloc[-67] > 0:
        factors["Momentum_3M"] = (close.iloc[-1] / close.iloc[-67] - 1) * 100
    if len(close) >= 133 and close.iloc[-133] > 0:
        factors["Momentum_6M"] = (close.iloc[-1] / close.iloc[-133] - 1) * 100

    if len(close) >= 15:
        delta = close.diff()
        gain = delta.clip(lower=0).rolling(14).mean()
        loss = (-delta.clip(upper=0)).rolling(14).mean()
        rs = gain / (loss + 1e-10)
        rsi = 100 - (100 / (1 + rs))
        if pd.notna(rsi.iloc[-1]):
            factors["RSI"] = float(rsi.iloc[-1])

    if len(close) >= 35:
        ema12 = close.ewm(span=12).mean()
        ema26 = close.ewm(span=26).mean()
        dif = ema12 - ema26
        dea = dif.ewm(span=9).mean()
        if pd.notna(dif.iloc[-1]) and pd.notna(dea.iloc[-1]):
            factors["MACD"] = float(dif.iloc[-1] - dea.iloc[-1])

    if len(close) >= 21:
        ret = close.pct_change().dropna()
        if len(ret) >= 20:
            factors["Volatility"] = float(ret.iloc[-20:].std() * np.sqrt(252) * 100)

    if turnover is not None and len(turnover) > 0 and pd.notna(turnover.iloc[-1]):
        factors["turnover_rate"] = float(turnover.iloc[-1])

    if vol is not None and len(vol) >= 6:
        avg5 = vol.iloc[-6:-1].mean()
        if avg5 > 0 and pd.notna(vol.iloc[-1]):
            factors["volume_ratio"] = float(vol.iloc[-1] / avg5)

    if pe is not None and len(pe) > 0 and pd.notna(pe.iloc[-1]) and pe.iloc[-1] > 0:
        factors["pe_ratio"] = float(pe.iloc[-1])
    if pe_ttm is not None and len(pe_ttm) > 0 and pd.notna(pe_ttm.iloc[-1]) and pe_ttm.iloc[-1] > 0:
        factors["pe_ttm"] = float(pe_ttm.iloc[-1])
    if pb is not None and len(pb) > 0 and pd.notna(pb.iloc[-1]) and pb.iloc[-1] > 0:
        factors["pb_ratio"] = float(pb.iloc[-1])
    if ps is not None and len(ps) > 0 and pd.notna(ps.iloc[-1]) and ps.iloc[-1] > 0:
        factors["ps_ratio"] = float(ps.iloc[-1])
    if ps_ttm is not None and len(ps_ttm) > 0 and pd.notna(ps_ttm.iloc[-1]) and ps_ttm.iloc[-1] > 0:
        factors["ps_ttm"] = float(ps_ttm.iloc[-1])
    if div is not None and len(div) > 0 and pd.notna(div.iloc[-1]):
        factors["dv_ratio"] = float(div.iloc[-1])
    if div_ttm is not None and len(div_ttm) > 0 and pd.notna(div_ttm.iloc[-1]):
        factors["dv_ttm_ratio"] = float(div_ttm.iloc[-1])

    factors["close"] = float(close.iloc[-1])

    return {k: v for k, v in factors.items() if v is not None and pd.notna(v) and np.isfinite(v)}


VALUE_CONFIG = {
    "pb_ratio": {"name": "PB", "weight": 0.30, "direction": -1},
    "turnover_rate": {"name": "换手率", "weight": 0.25, "direction": -1},
    "Momentum_6M": {"name": "6月动量", "weight": 0.20, "direction": -1},
    "dv_ttm_ratio": {"name": "股息率TTM", "weight": 0.15, "direction": 1},
    "Volatility": {"name": "波动率", "weight": 0.10, "direction": -1},
}

GROWTH_CONFIG = {
    "Momentum_5D": {"name": "5日动量", "weight": 0.20, "direction": 1},
    "Momentum_1M": {"name": "1月动量", "weight": 0.25, "direction": 1},
    "Momentum_3M": {"name": "3月动量", "weight": 0.20, "direction": 1},
    "volume_ratio": {"name": "量比", "weight": 0.15, "direction": 1},
    "turnover_rate": {"name": "换手率", "weight": 0.20, "direction": 1},
}


def score_stocks(factor_data, config, neutralize=False):
    if not factor_data:
        return []
    df = pd.DataFrame(factor_data).T
    if df.empty:
        return []

    available = [c for c in config.keys() if c in df.columns]
    if len(available) < 2:
        return []

    valid_mask = df[available].notna().sum(axis=1) >= 2
    scoring_df = df[valid_mask].copy()

    for col in available:
        cfg = config[col]
        series = scoring_df[col].dropna()
        if len(series) < 5:
            continue
        q_low = series.quantile(0.01)
        q_high = series.quantile(0.99)
        clipped = scoring_df[col].clip(lower=q_low, upper=q_high)
        ranked = clipped.rank(pct=True)
        if cfg["direction"] == -1:
            ranked = 1 - ranked
        scoring_df[f"{col}_score"] = ranked * cfg["weight"]

    score_cols = [f"{col}_score" for col in available if f"{col}_score" in scoring_df.columns]
    if score_cols:
        scoring_df["score"] = scoring_df[score_cols].sum(axis=1)
    else:
        return []

    scoring_df = scoring_df.sort_values("score", ascending=False)
    return [(idx, row.get("close", 0), row["score"]) for idx, row in scoring_df.iterrows()]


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
        except Exception:
            pass
        return None

    def total_value(self, all_data, date):
        total = self.cash
        for ticker, pos in self.positions.items():
            price = self.get_price(all_data, ticker, date)
            if price and np.isfinite(price):
                total += pos["shares"] * price
        return total

    def rebalance(self, all_data, date, target_tickers, date_label=""):
        current_tickers = set(self.positions.keys())
        target_set = set(t for t, _, _ in target_tickers)

        for ticker in list(current_tickers - target_set):
            price = self.get_price(all_data, ticker, date)
            if price and price > 0:
                shares = self.positions[ticker]["shares"]
                value = shares * price
                cost = value * COMMISSION_RATE + value * STAMP_TAX_RATE
                self.cash += value - cost
                self.trade_log.append({
                    "date": date_label, "ticker": ticker, "action": "SELL",
                    "shares": shares, "price": round(price, 2), "value": round(value, 2),
                })
                del self.positions[ticker]

        current_value = self.total_value(all_data, date)
        if not np.isfinite(current_value) or current_value <= 0:
            return
        target_value_per_stock = current_value / max(len(target_tickers), 1)

        for ticker, price, score in target_tickers:
            if ticker in self.positions:
                continue
            if not price or price <= 0 or not np.isfinite(price):
                continue
            shares = int(target_value_per_stock / price / 100) * 100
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
            self.trade_log.append({
                "date": date_label, "ticker": ticker, "action": "BUY",
                "shares": shares, "price": round(price, 2), "value": round(cost_val, 2),
            })

    def record(self, all_data, date, date_label=""):
        value = self.total_value(all_data, date)
        if not np.isfinite(value) or value <= 0:
            value = self.cash
        if value > self.peak_value:
            self.peak_value = value
        dd = (value - self.peak_value) / self.peak_value * 100
        if dd < self.max_drawdown:
            self.max_drawdown = dd

        pos_values = {}
        for ticker, pos in self.positions.items():
            price = self.get_price(all_data, ticker, date)
            if price:
                pos_values[ticker] = round(pos["shares"] * price, 2)

        self.history.append({
            "date": date_label,
            "total_value": round(value, 2),
            "cash": round(self.cash, 2),
            "return_pct": round((value / self.initial_capital - 1) * 100, 2),
            "drawdown_pct": round(dd, 2),
            "positions": pos_values,
            "num_positions": len(self.positions),
        })

    def summary(self):
        if not self.history:
            return {}
        final = self.history[-1]
        returns = [h["return_pct"] for h in self.history]
        max_ret = max(returns) if returns else 0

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
            "strategy": self.name,
            "initial_capital": self.initial_capital,
            "final_value": final["total_value"],
            "total_return_pct": final["return_pct"],
            "max_return_pct": round(max_ret, 2),
            "max_drawdown_pct": round(self.max_drawdown, 2),
            "annualized_return": round(ann_ret * 100, 2),
            "annualized_volatility": round(ann_vol * 100, 2),
            "sharpe_ratio": round(sharpe, 2),
            "total_trades": total_trades,
            "buy_trades": buy_trades,
            "sell_trades": total_trades - buy_trades,
            "num_rebalances": len(self.history),
        }


def run_backtest():
    print("Loading stock data...")
    all_data = load_all_stocks()
    print(f"  Loaded {len(all_data)} stocks")

    print("Finding trading Fridays...")
    fridays = get_trading_fridays(all_data, START_DATE, END_DATE)
    print(f"  Found {len(fridays)} rebalance dates")
    if fridays:
        print(f"  From {fridays[0].strftime('%Y-%m-%d')} to {fridays[-1].strftime('%Y-%m-%d')}")

    sample_tickers = sorted(all_data.keys())

    portfolios = {
        "S1_纯价值": Portfolio("S1_纯价值"),
        "S2_纯成长": Portfolio("S2_纯成长"),
        "S3_均衡V50G50": Portfolio("S3_均衡V50G50"),
        "S4_激进V30G70": Portfolio("S4_激进V30G70"),
        "S5_择时动态": Portfolio("S5_择时动态"),
        "S6_行业轮动": Portfolio("S6_行业轮动"),
    }

    for i, friday in enumerate(fridays):
        date_str = friday.strftime("%Y-%m-%d")
        week_num = i + 1
        print(f"\n  Week {week_num}/{len(fridays)}: {date_str}")

        factor_data = {}
        for ticker in sample_tickers:
            try:
                f = calc_factors_at_date(all_data[ticker], friday)
                if f and len(f) >= 3:
                    factor_data[ticker] = f
            except Exception as e:
                pass
        print(f"    Factors calculated: {len(factor_data)} stocks")

        if not factor_data:
            for name, portfolio in portfolios.items():
                portfolio.record(all_data, friday, date_str)
            continue

        v_scored = score_stocks(factor_data, VALUE_CONFIG)
        g_scored = score_stocks(factor_data, GROWTH_CONFIG)

        v_top = [(t, factor_data[t].get("close", 0), s) for t, _, s in v_scored[:STOCKS_PER_LEG] if t in factor_data]
        g_top = [(t, factor_data[t].get("close", 0), s) for t, _, s in g_scored[:STOCKS_PER_LEG] if t in factor_data]

        portfolios["S1_纯价值"].rebalance(all_data, friday, v_top, date_str)
        portfolios["S2_纯成长"].rebalance(all_data, friday, g_top, date_str)
        portfolios["S3_均衡V50G50"].rebalance(all_data, friday, v_top[:5] + g_top[:5], date_str)
        portfolios["S4_激进V30G70"].rebalance(all_data, friday, v_top[:3] + g_top[:7], date_str)

        timed_config = {}
        for k, cfg in VALUE_CONFIG.items():
            timed_config[k] = cfg.copy()
        for k, cfg in GROWTH_CONFIG.items():
            timed_config[k] = cfg.copy()

        if i > 4:
            for k in list(timed_config.keys()):
                if k in factor_data:
                    vals = [factor_data[t].get(k) for t in factor_data if factor_data[t].get(k) is not None]
                    if len(vals) > 10:
                        std = np.std(vals)
                        if std > 0:
                            timed_config[k]["weight"] *= 1.2
                        else:
                            timed_config[k]["weight"] *= 0.8

        timed_scored = score_stocks(factor_data, timed_config)
        timed_top = [(t, factor_data[t].get("close", 0), s) for t, _, s in timed_scored[:STOCKS_PER_LEG*2] if t in factor_data]
        portfolios["S5_择时动态"].rebalance(all_data, friday, timed_top, date_str)

        sector_stocks = defaultdict(list)
        for ticker, f in factor_data.items():
            sector = classify_sector(ticker)
            sector_stocks[sector].append((ticker, f))

        sector_momentum = {}
        for sector, stocks in sector_stocks.items():
            moms = [s[1].get("Momentum_1M", 0) for s in stocks if s[1].get("Momentum_1M") is not None and np.isfinite(s[1].get("Momentum_1M", 0))]
            if moms:
                sector_momentum[sector] = np.mean(moms)

        top_sectors = sorted(sector_momentum.items(), key=lambda x: -x[1])[:3]
        rotation_stocks = []
        for sector, _ in top_sectors:
            for ticker, f in sector_stocks[sector]:
                rotation_stocks.append((ticker, f.get("close", 0), f.get("Momentum_1M", 0)))
        rotation_stocks.sort(key=lambda x: -x[2] if x[2] is not None and np.isfinite(x[2]) else 0)
        portfolios["S6_行业轮动"].rebalance(all_data, friday, rotation_stocks[:STOCKS_PER_LEG*2], date_str)

        for name, portfolio in portfolios.items():
            portfolio.record(all_data, friday, date_str)

        if week_num % 4 == 0:
            print(f"\n    === 月度复盘 (Week {week_num}) ===")
            for name, portfolio in portfolios.items():
                h = portfolio.history[-1]
                print(f"    {name}: 价值{h['total_value']:.0f} 收益{h['return_pct']:+.2f}% 回撤{h['drawdown_pct']:.2f}% 持仓{h['num_positions']}只")

    print("\n" + "=" * 80)
    print("  BACKTEST RESULTS SUMMARY")
    print("=" * 80)

    results = []
    for name, portfolio in portfolios.items():
        s = portfolio.summary()
        results.append(s)
        print(f"\n  {name}:")
        print(f"    最终价值: {s['final_value']:,.0f}")
        print(f"    总收益: {s['total_return_pct']:+.2f}%")
        print(f"    最大收益: {s['max_return_pct']:+.2f}%")
        print(f"    最大回撤: {s['max_drawdown_pct']:.2f}%")
        print(f"    年化收益: {s['annualized_return']:+.2f}%")
        print(f"    年化波动: {s['annualized_volatility']:.2f}%")
        print(f"    Sharpe: {s['sharpe_ratio']:.2f}")
        print(f"    交易次数: {s['total_trades']} (买{s['buy_trades']}/卖{s['sell_trades']})")

    results_df = pd.DataFrame(results)
    results_df = results_df.sort_values("sharpe_ratio", ascending=False)
    results_df.to_csv("d:/trandingagent/backtest_summary.csv", index=False, encoding="utf-8-sig")

    for name, portfolio in portfolios.items():
        hist_df = pd.DataFrame(portfolio.history)
        hist_df.to_csv(f"d:/trandingagent/backtest_{name}.csv", index=False, encoding="utf-8-sig")

    print("\n\n  === STRATEGY RANKING (by Sharpe) ===")
    for i, (_, row) in enumerate(results_df.iterrows()):
        medal = "1st" if i == 0 else "2nd" if i == 1 else "3rd" if i == 2 else "   "
        print(f"  {medal} {row['strategy']}: Sharpe={row['sharpe_ratio']:.2f} Return={row['total_return_pct']:+.2f}% MDD={row['max_drawdown_pct']:.2f}%")

    best = results_df.iloc[0]
    print(f"\n  BEST: {best['strategy']}")
    print(f"     Sharpe={best['sharpe_ratio']:.2f} Return={best['total_return_pct']:+.2f}% MDD={best['max_drawdown_pct']:.2f}%")

    return results


if __name__ == "__main__":
    results = run_backtest()
