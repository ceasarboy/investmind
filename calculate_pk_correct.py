"""Calculate PK results with correct cumulative returns"""
import baostock as bs
import pandas as pd

# All 20 stocks
tickers = [
    ("sh.600000", "浦发银行", "AI"), ("sh.601800", "中国交建", "AI"),
    ("sz.000877", "天山股份", "AI"), ("sh.601186", "中国铁建", "AI"),
    ("sh.600373", "中文传媒", "AI"), ("sh.600997", "开滦股份", "AI"),
    ("sh.601686", "友发集团", "AI"), ("sh.601166", "兴业银行", "AI"),
    ("sz.002050", "三花智控", "USER"), ("sz.002938", "鹏鼎控股", "USER"),
    ("sh.600584", "长电科技", "USER"), ("sh.688820", "盛合晶微", "USER"),
    ("sh.688212", "澳华内镜", "USER"), ("sz.003031", "中瓷电子", "USER"),
    ("sh.600941", "中国移动", "USER"), ("sh.600406", "国电南瑞", "USER"),
]

lg = bs.login()

# Get prices for all stocks
prices = {}
for code, name, _ in tickers:
    rs = bs.query_history_k_data_plus(code,
        'date,close',
        start_date='2026-05-15', end_date='2026-05-19',
        frequency='d', adjustflag='3')
    data_list = []
    while (rs.error_code == '0') & rs.next():
        data_list.append(rs.get_row_data())
    if data_list:
        df = pd.DataFrame(data_list, columns=rs.fields)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        prices[code] = {
            'name': name,
            'start_price': float(df.iloc[0]['close']),  # 5/15 price
            'end_price': float(df.iloc[-1]['close']),   # 5/19 price
        }

bs.logout()

# AI portfolio
ai_portfolio = {
    "sh.600000": 47500, "sh.601800": 47500, "sz.000877": 47500,
    "sh.601186": 47500, "sh.600373": 47500, "sh.600997": 47500,
    "sh.601686": 47500, "sh.601166": 47500,
}

# User portfolio
user_portfolio = {
    "sz.002050": 41250, "sz.002938": 41250, "sh.600584": 41250,
    "sh.688820": 41250, "sh.688212": 50000, "sz.003031": 41250,
    "sh.600941": 41250, "sh.600373": 41250, "sh.600406": 41250,
}

def calc_portfolio(portfolio, name):
    print(f"\n{'='*80}")
    print(f"  {name}")
    print(f"{'='*80}")
    
    total_alloc = sum(portfolio.values())
    total_value = 0
    
    print(f"\n  {'股票':<10} {'配置(万)':>8} {'建仓价':>8} {'最新价':>8} {'涨幅':>8} {'市值(万)':>8} {'盈亏(万)':>8}")
    print(f"  {'-'*10} {'-'*8} {'-'*8} {'-'*8} {'-'*8} {'-'*8} {'-'*8}")
    
    for code, alloc in portfolio.items():
        if code in prices:
            start_price = prices[code]['start_price']
            end_price = prices[code]['end_price']
            cum_return = (end_price / start_price - 1) * 100
            shares = int(alloc / start_price / 100) * 100
            value = shares * end_price
            profit = value - alloc
            total_value += value
            print(f"  {prices[code]['name']:<10} {alloc/10000:>8.2f} {start_price:>8.2f} {end_price:>8.2f} {cum_return:>+7.2f}% {value/10000:>8.2f} {profit/10000:>+8.2f}")
        else:
            print(f"  {code:<10} {alloc/10000:>8.2f} {'N/A':>8} {'N/A':>8} {'N/A':>8} {'N/A':>8} {'N/A':>8}")
    
    total_return = (total_value / total_alloc - 1) * 100
    total_profit = total_value - total_alloc
    print(f"\n  {'总计':<10} {total_alloc/10000:>8.2f} {'':>8} {'':>8} {'':>8} {total_value/10000:>8.2f} {total_profit/10000:>+8.2f} ({total_return:+.2f}%)")
    
    return total_return

print("=" * 80)
print("📊 持仓PK复盘 - 2026-05-19 (修正版)")
print("建仓日期: 2026-05-15")
print("复盘日期: 2026-05-19")
print("数据来源: baostock")
print("=" * 80)

ai_return = calc_portfolio(ai_portfolio, "🤖 AI (S1纯价值)")
user_return = calc_portfolio(user_portfolio, "👤 用户 (成长+价值混合)")

print(f"\n{'='*80}")
print(f"  🎯 PK结果")
print(f"{'='*80}")
print(f"\n  AI组合:   {ai_return:+.2f}%")
print(f"  用户组合: {user_return:+.2f}%")

diff = user_return - ai_return
if diff > 0:
    print(f"\n  🎉 用户领先 AI {diff:.2f}%")
else:
    print(f"\n  🎉 AI领先 用户 {abs(diff):.2f}%")

# Show all stocks sorted by return
print(f"\n{'='*80}")
print(f"  📊 所有股票涨幅排名")
print(f"{'='*80}")
all_stocks = []
for code, p in prices.items():
    cum_return = (p['end_price'] / p['start_price'] - 1) * 100
    portfolio = "AI" if code in ai_portfolio else "用户"
    all_stocks.append({"name": p["name"], "return": cum_return, "portfolio": portfolio})

all_stocks.sort(key=lambda x: x["return"], reverse=True)
for i, s in enumerate(all_stocks, 1):
    print(f"  #{i:2d} {s['name']:<10} {s['return']:>+7.2f}% ({s['portfolio']})")
