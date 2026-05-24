import sys
sys.path.insert(0, 'd:/trandingagent/deer-flow/skills/custom/factor-analysis')
import akshare as ak

tickers = ['003031', '002938', '002050', '688820', '688212', '600584', '600941', '600373', '600406']
names = ['中瓷电子', '鹏鼎控股', '三花智控', '盛合晶微', '澳华内镜', '长电科技', '中国移动', '中文传媒', '国电南瑞']

print('📊 用户组合最新数据 (AKShare实时查询)')
print('=' * 70)
print()

for ticker, name in zip(tickers, names):
    try:
        df = ak.stock_zh_a_hist(symbol=ticker, period='daily', start_date='20260501', end_date='20260519')
        if not df.empty:
            df = df.sort_values('日期')
            last = df.iloc[-1]
            prev = df.iloc[-2] if len(df) > 1 else last
            pct = (last['收盘'] / prev['收盘'] - 1) * 100
            print(f'{name}({ticker}): 最新={last["收盘"]:.2f}, 涨{pct:+.2f}%, 日期={last["日期"]}')
        else:
            print(f'{name}({ticker}): 数据为空')
    except Exception as e:
        print(f'{name}({ticker}): Error: {type(e).__name__}: {str(e)[:30]}')

print()
print('数据来源: AKShare stock_zh_a_hist接口')
