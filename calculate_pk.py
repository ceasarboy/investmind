"""Calculate PK results with baostock data"""
import json

# Load baostock prices
with open("d:/trandingagent/baostock_prices.json", "r", encoding="utf-8") as f:
    prices = json.load(f)

# AI portfolio
ai_portfolio = {
    "sh.600000": {"name": "浦发银行", "allocation": 47500},
    "sh.601800": {"name": "中国交建", "allocation": 47500},
    "sz.000877": {"name": "天山股份", "allocation": 47500},
    "sh.601186": {"name": "中国铁建", "allocation": 47500},
    "sh.600373": {"name": "中文传媒", "allocation": 47500},
    "sh.600997": {"name": "开滦股份", "allocation": 47500},
    "sh.601686": {"name": "友发集团", "allocation": 47500},
    "sh.601166": {"name": "兴业银行", "allocation": 47500},
}

# User portfolio
user_portfolio = {
    "sz.002050": {"name": "三花智控", "allocation": 41250},
    "sz.002938": {"name": "鹏鼎控股", "allocation": 41250},
    "sh.600584": {"name": "长电科技", "allocation": 41250},
    "sh.688820": {"name": "盛合晶微", "allocation": 41250},
    "sh.688212": {"name": "澳华内镜", "allocation": 50000},
    "sz.003031": {"name": "中瓷电子", "allocation": 41250},
    "sh.600941": {"name": "中国移动", "allocation": 41250},
    "sh.600373": {"name": "中文传媒", "allocation": 41250},
    "sh.600406": {"name": "国电南瑞", "allocation": 41250},
}

def calc_portfolio(portfolio, name):
    print(f"\n{'='*80}")
    print(f"  {name}")
    print(f"{'='*80}")
    
    total_alloc = sum(p["allocation"] for p in portfolio.values())
    total_value = 0
    
    print(f"\n  {'股票':<10} {'配置(万)':>8} {'最新价':>8} {'持仓(股)':>8} {'市值(万)':>8} {'盈亏(万)':>8} {'盈亏%':>8}")
    print(f"  {'-'*10} {'-'*8} {'-'*8} {'-'*8} {'-'*8} {'-'*8} {'-'*8}")
    
    for code, info in portfolio.items():
        if code in prices:
            price = prices[code]["close"]
            alloc = info["allocation"]
            shares = int(alloc / price / 100) * 100
            value = shares * price
            profit = value - alloc
            profit_pct = (value / alloc - 1) * 100
            total_value += value
            print(f"  {info['name']:<10} {alloc/10000:>8.2f} {price:>8.2f} {shares:>8} {value/10000:>8.2f} {profit/10000:>+8.2f} {profit_pct:>+7.2f}%")
        else:
            print(f"  {info['name']:<10} {info['allocation']/10000:>8.2f} {'N/A':>8} {'N/A':>8} {'N/A':>8} {'N/A':>8} {'N/A':>8}")
    
    total_profit = total_value - total_alloc
    total_return = (total_value / total_alloc - 1) * 100
    
    print(f"\n  {'总计':<10} {total_alloc/10000:>8.2f} {'':>8} {'':>8} {total_value/10000:>8.2f} {total_profit/10000:>+8.2f} {total_return:>+7.2f}%")
    
    return {"total_return": total_return, "total_value": total_value}

print("=" * 80)
print("📊 持仓PK复盘 - 2026-05-19")
print("建仓日期: 2026-05-17")
print("复盘日期: 2026-05-19")
print("数据来源: baostock")
print("=" * 80)

ai_result = calc_portfolio(ai_portfolio, "🤖 AI (S1纯价值)")
user_result = calc_portfolio(user_portfolio, "👤 用户 (成长+价值混合)")

print(f"\n{'='*80}")
print(f"  🎯 PK结果")
print(f"{'='*80}")
print(f"\n  AI组合:   {ai_result['total_return']:+.2f}%")
print(f"  用户组合: {user_result['total_return']:+.2f}%")

diff = user_result["total_return"] - ai_result["total_return"]
if diff > 0:
    print(f"\n  🎉 用户领先 AI {diff:.2f}%")
else:
    print(f"\n  🎉 AI领先 用户 {abs(diff):.2f}%")

# Best/worst performers
print(f"\n{'='*80}")
print(f"  📈 表现最好的股票")
print(f"{'='*80}")
all_stocks = []
for code, p in prices.items():
    all_stocks.append({"name": p["name"], "code": code, "pct": p["pctChg"]})
all_stocks.sort(key=lambda x: x["pct"], reverse=True)
for i, s in enumerate(all_stocks[:5], 1):
    portfolio = "AI" if s["code"] in ai_portfolio else "用户"
    print(f"  #{i} {s['name']:<10} {s['pct']:+.2f}% ({portfolio})")

print(f"\n{'='*80}")
print(f"  📉 表现最差的股票")
print(f"{'='*80}")
all_stocks.sort(key=lambda x: x["pct"])
for i, s in enumerate(all_stocks[:5], 1):
    portfolio = "AI" if s["code"] in ai_portfolio else "用户"
    print(f"  #{i} {s['name']:<10} {s['pct']:+.2f}% ({portfolio})")
