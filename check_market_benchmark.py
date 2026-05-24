"""Check market benchmark performance during backtest periods
to understand if the losses are strategy-specific or market-wide.
"""
import sys, logging
logging.basicConfig(level=logging.WARNING)
import numpy as np
import pandas as pd

sys.path.insert(0, 'd:/trandingagent/deer-flow/skills/custom/factor-analysis')
from tools.local_data_store import _read_csv, _build_csv_ticker_map

PERIODS = [
    ("P1_2024H2", "2024-05-01", "2024-12-01"),
    ("P2_2024H2to2025H1", "2024-11-01", "2025-05-01"),
    ("P3_2025H1", "2025-05-01", "2025-12-01"),
    ("P0_2025H2to2026H1", "2025-12-01", "2026-05-01"),
]

INDEX_TICKERS = {
    "000001": "上证指数",
    "399001": "深证成指",
    "399006": "创业板指",
}

def main():
    for period_name, start, end in PERIODS:
        print(f"\n{'='*60}")
        print(f"  [{period_name}] {start} to {end}")
        print(f"{'='*60}")

        for ticker, name in INDEX_TICKERS.items():
            df = _read_csv(ticker)
            if df.empty:
                print(f"  {name}({ticker}): 无数据")
                continue
            df["date"] = pd.to_datetime(df["date"])
            df = df.set_index("date").sort_index()

            start_ts = pd.Timestamp(start)
            end_ts = pd.Timestamp(end)

            mask = (df.index >= start_ts) & (df.index <= end_ts)
            period_df = df[mask]

            if period_df.empty:
                start_loc = df.index.get_indexer([start_ts], method="ffill")[0]
                end_loc = df.index.get_indexer([end_ts], method="ffill")[0]
                if start_loc >= 0 and end_loc >= 0:
                    period_df = df.iloc[start_loc:end_loc+1]

            if period_df.empty:
                print(f"  {name}({ticker}): 无数据")
                continue

            first_close = period_df["close"].iloc[0]
            last_close = period_df["close"].iloc[-1]
            ret = (last_close / first_close - 1) * 100
            peak = period_df["close"].max()
            mdd = ((period_df["close"] / peak - 1).min()) * 100

            print(f"  {name}({ticker}): {first_close:.2f} → {last_close:.2f}  收益={ret:+.2f}%  最大回撤={mdd:.2f}%  交易日={len(period_df)}")

        all_data = {}
        ticker_map = _build_csv_ticker_map()
        tickers = sorted(ticker_map.keys())[:500]
        for t in tickers:
            df = _read_csv(t)
            if df.empty or len(df) < 120:
                continue
            df["date"] = pd.to_datetime(df["date"])
            df = df.set_index("date").sort_index()
            all_data[t] = df

        start_ts = pd.Timestamp(start)
        end_ts = pd.Timestamp(end)
        stock_returns = []
        for t, df in all_data.items():
            mask = (df.index >= start_ts) & (df.index <= end_ts)
            period_df = df[mask]
            if len(period_df) < 10:
                continue
            first = period_df["close"].iloc[0]
            last = period_df["close"].iloc[-1]
            if first > 0:
                stock_returns.append((last / first - 1) * 100)

        if stock_returns:
            arr = np.array(stock_returns)
            print(f"\n  股票池({len(arr)}只)统计:")
            print(f"    平均收益: {np.mean(arr):+.2f}%")
            print(f"    中位数收益: {np.median(arr):+.2f}%")
            print(f"    上涨比例: {(arr > 0).sum()}/{len(arr)} = {(arr > 0).mean()*100:.1f}%")
            print(f"    最好: {np.max(arr):+.2f}%  最差: {np.min(arr):+.2f}%")

if __name__ == "__main__":
    main()
