import os
import pandas as pd

stocks_dir = 'd:/trandingagent/stocks'
tickers = ['003031', '002938', '002050', '688820', '688212', '600584', '600941', '600373', '600406']
names = ['中瓷电子', '鹏鼎控股', '三花智控', '盛合晶微', '澳华内镜', '长电科技', '中国移动', '中文传媒', '国电南瑞']

print('检查本地CSV文件最新日期...')
header = '股票          代码      最新日期      最新价格      文件大小'
print(header)
print('-' * 60)

for ticker, name in zip(tickers, names):
    suffix = '.SZ.csv' if ticker.startswith('0') or ticker.startswith('3') else '.SH.csv'
    filepath = os.path.join(stocks_dir, ticker + suffix)
    if os.path.exists(filepath):
        df = pd.read_csv(filepath)
        if not df.empty and 'date' in df.columns:
            last_date = df['date'].iloc[-1]
            last_price = df['close'].iloc[-1]
            file_size = os.path.getsize(filepath)
            print(f'{name:<12} {ticker:<8} {last_date:<12} {last_price:>10.2f} {file_size:>10,}B')
        else:
            print(f'{name:<12} {ticker:<8} 无数据')
    else:
        print(f'{name:<12} {ticker:<8} 文件不存在')
