"""Get latest prices from baostock for PK review"""
import baostock as bs
import pandas as pd

# All 20 stocks
tickers = [
    # AI portfolio (8)
    ("sh.600000", "浦发银行"), ("sh.601800", "中国交建"), ("sz.000877", "天山股份"),
    ("sh.601186", "中国铁建"), ("sh.600373", "中文传媒"), ("sh.600997", "开滦股份"),
    ("sh.601686", "友发集团"), ("sh.601166", "兴业银行"),
    # User portfolio (9)
    ("sz.002050", "三花智控"), ("sz.002938", "鹏鼎控股"), ("sh.600584", "长电科技"),
    ("sh.688820", "盛合晶微"), ("sh.688212", "澳华内镜"), ("sz.003031", "中瓷电子"),
    ("sh.600941", "中国移动"), ("sh.600406", "国电南瑞"),
]

lg = bs.login()
print(f"Login: {lg.error_msg}")

results = {}
print(f"\n{'='*80}")
print(f"📊 20只股票最新价格 (baostock)")
print(f"{'='*80}")
print(f"\n{'股票':<10} {'代码':<12} {'日期':<12} {'最新价':>8} {'前收':>8} {'涨跌%':>8}")
print("-" * 60)

for code, name in tickers:
    try:
        rs = bs.query_history_k_data_plus(code,
            'date,close,preclose,pctChg',
            start_date='2026-05-15', end_date='2026-05-19',
            frequency='d', adjustflag='3')
        
        data_list = []
        while (rs.error_code == '0') & rs.next():
            data_list.append(rs.get_row_data())
        
        if data_list:
            df = pd.DataFrame(data_list, columns=rs.fields)
            df['date'] = pd.to_datetime(df['date'])
            df = df.sort_values('date')
            last = df.iloc[-1]
            
            results[code] = {
                'name': name,
                'date': last['date'],
                'close': float(last['close']),
                'preclose': float(last['preclose']),
                'pctChg': float(last['pctChg'])
            }
            print(f"{name:<10} {code:<12} {last['date']:<12} {float(last['close']):>8.2f} {float(last['preclose']):>8.2f} {float(last['pctChg']):>+7.2f}%")
        else:
            print(f"{name:<10} {code:<12} 无数据")
    except Exception as e:
        print(f"{name:<10} {code:<12} Error: {str(e)[:20]}")

bs.logout()

# Save results
import json
with open("d:/trandingagent/baostock_prices.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2, default=str)
print(f"\n价格已保存到 baostock_prices.json")
