"""Portfolio Performance Review - Correct Calculation"""
import sys
sys.path.insert(0, 'd:/trandingagent/deer-flow/skills/custom/factor-analysis')
from tools.local_data_store import _read_csv
import pandas as pd

AI_PORTFOLIO = {
    "600000": {"name": "浦发银行", "allocation": 47500},
    "601800": {"name": "中国交建", "allocation": 47500},
    "000877": {"name": "天山股份", "allocation": 47500},
    "601186": {"name": "中国铁建", "allocation": 47500},
    "600373": {"name": "中文传媒", "allocation": 47500},
    "600997": {"name": "开滦股份", "allocation": 47500},
    "601686": {"name": "友发集团", "allocation": 47500},
    "601166": {"name": "兴业银行", "allocation": 47500},
}

USER_PORTFOLIO = {
    "002050": {"name": "三花智控", "allocation": 41250},
    "002938": {"name": "鹏鼎控股", "allocation": 41250},
    "600584": {"name": "长电科技", "allocation": 41250},
    "688820": {"name": "盛合晶微", "allocation": 41250},
    "688212": {"name": "澳华内镜", "allocation": 50000},
    "003031": {"name": "中瓷电子", "allocation": 41250},
    "600941": {"name": "中国移动", "allocation": 41250},
    "600373": {"name": "中文传媒", "allocation": 41250},
    "600406": {"name": "国电南瑞", "allocation": 41250},
}

def get_latest_price(ticker):
    try:
        df = _read_csv(ticker)
        if df.empty:
            return None
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date")
        return df["close"].iloc[-1]
    except:
        return None

def calculate_portfolio(portfolio, name):
    print(f"\n{'='*80}")
    print(f"  {name}组合")
    print(f"  (数据截止: 2026-05-15)")
    print(f"{'='*80}")
    
    total_allocation = sum(p["allocation"] for p in portfolio.values())
    total_value = 0
    details = []
    
    print(f"\n  {'股票':<12} {'配置(万)':>10} {'现价':>8} {'市值(万)':>10} {'收益(万)':>10}")
    print(f"  {'-'*12} {'-'*10} {'-'*8} {'-'*10} {'-'*10}")
    
    for ticker, info in portfolio.items():
        price = get_latest_price(ticker)
        allocation = info["allocation"]
        
        if price is None:
            print(f"  {info['name']:<12} {allocation/10000:>9.2f}万 {'N/A':>8} {'N/A':>10} {'N/A':>10}")
        else:
            shares = int(allocation / price / 100) * 100
            current_value = shares * price
            profit = current_value - allocation
            total_value += current_value
            print(f"  {info['name']:<12} {allocation/10000:>9.2f}万 {price:>8.2f} {current_value/10000:>9.2f}万 {profit/10000:>+9.2f}万")
            details.append({"name": info["name"], "profit": profit})
    
    total_profit = total_value - total_allocation
    total_return = (total_profit / total_allocation) * 100
    
    print(f"\n  {'总计':<12} {total_allocation/10000:>9.2f}万 {'':>8} {total_value/10000:>9.2f}万 {total_profit/10000:>+9.2f}万 ({total_return:+.2f}%)")
    
    return {"total_profit": total_profit, "total_return": total_return, "details": details}

def main():
    print(f"📊 持仓PK复盘 - 2026-05-15数据")
    print(f"建仓日期: 2026-05-17")
    print(f"数据日期: 2026-05-15 (缺少周五和周一数据)")
    
    ai_result = calculate_portfolio(AI_PORTFOLIO, "🤖 AI (S1纯价值)")
    user_result = calculate_portfolio(USER_PORTFOLIO, "👤 用户 (成长+价值混合)")
    
    print(f"\n{'='*80}")
    print(f"  🎯 PK结果对比 (基于2026-05-15数据)")
    print(f"{'='*80}")
    print(f"\n  {'组合':<20} {'初始(万)':>10} {'市值(万)':>10} {'收益(万)':>10} {'收益率':>10}")
    print(f"  {'-'*20} {'-'*10} {'-'*10} {'-'*10} {'-'*10}")
    
    ai_total = sum(p["allocation"] for p in AI_PORTFOLIO.values())
    user_total = sum(p["allocation"] for p in USER_PORTFOLIO.values())
    
    print(f"  AI (价值) {'':<9} {ai_total/10000:>9.2f} {ai_total/10000 + ai_result['total_profit']/10000:>10.2f} {ai_result['total_profit']/10000:>+10.2f} {ai_result['total_return']:>+10.2f}%")
    print(f"  用户 (混合) {'':<7} {user_total/10000:>9.2f} {user_total/10000 + user_result['total_profit']/10000:>10.2f} {user_result['total_profit']/10000:>+10.2f} {user_result['total_return']:>+10.2f}%")
    
    diff = user_result["total_return"] - ai_result["total_return"]
    print(f"\n  领先: {'用户' if diff > 0 else 'AI'} (+{abs(diff):.2f}%)")
    
    print(f"\n{'='*80}")
    print(f"  ⚠️ 注意")
    print(f"{'='*80}")
    print(f"\n  CSV数据只到2026-05-15，缺少5/16(周五)和5/19(周一)数据")
    print(f"  如果这两天中瓷电子和鹏鼎控股上涨，你的组合收益会更好")
    print(f"  请提供更新的数据文件，我可以重新计算")

if __name__ == "__main__":
    main()
