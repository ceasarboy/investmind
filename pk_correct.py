"""Correct PK calculation using weighted average returns"""
import baostock as bs
import pandas as pd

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

ai_alloc = {
    "sh.600000": 47500, "sh.601800": 47500, "sz.000877": 47500,
    "sh.601186": 47500, "sh.600373": 47500, "sh.600997": 47500,
    "sh.601686": 47500, "sh.601166": 47500,
}
user_alloc = {
    "sz.002050": 41250, "sz.002938": 41250, "sh.600584": 41250,
    "sh.688820": 41250, "sh.688212": 50000, "sz.003031": 41250,
    "sh.600941": 41250, "sh.600373": 41250, "sh.600406": 41250,
}

lg = bs.login()
prices = {}
for code, name, _ in tickers:
    rs = bs.query_history_k_data_plus(code, "date,close",
        start_date="2026-05-15", end_date="2026-05-19", frequency="d", adjustflag="3")
    data_list = []
    while (rs.error_code == "0") & rs.next():
        data_list.append(rs.get_row_data())
    if data_list:
        df = pd.DataFrame(data_list, columns=rs.fields)
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date")
        prices[code] = {
            "name": name,
            "start": float(df.iloc[0]["close"]),
            "end": float(df.iloc[-1]["close"]),
        }
bs.logout()

# Correct: weighted average return
print("=" * 70)
print("PK Review 2026-05-19 (Weighted Average Return)")
print("Start: 2026-05-15 | End: 2026-05-19")
print("=" * 70)

for portfolio_name, portfolio_alloc in [
    ("AI (Value)", ai_alloc),
    ("User (Growth+Value)", user_alloc),
]:
    total_alloc = sum(portfolio_alloc.values())
    weighted_return = 0
    up_count = 0
    down_count = 0

    print(f"\n{portfolio_name} (Total: {total_alloc/10000:.2f}wan)")
    print(f"  Stock        Alloc    Start    End      Ret%    Contrib")
    print("  " + "-" * 60)

    for code, alloc in portfolio_alloc.items():
        if code in prices:
            p = prices[code]
            ret = (p["end"] / p["start"] - 1) * 100
            weight = alloc / total_alloc
            contribution = weight * ret
            weighted_return += contribution
            if ret >= 0:
                up_count += 1
            else:
                down_count += 1
            print(f"  {p['name']:<10} {alloc/10000:>6.2f}w {p['start']:>8.2f} {p['end']:>8.2f} {ret:>+7.2f}% {contribution:>+6.2f}%")

    print("  " + "-" * 60)
    print(f"  Up:{up_count} Down:{down_count} | Portfolio Return: {weighted_return:+.2f}%")

# Final
ai_ret = sum((prices[c]["end"]/prices[c]["start"]-1)*100 * a/380000 for c, a in ai_alloc.items() if c in prices)
user_ret = sum((prices[c]["end"]/prices[c]["start"]-1)*100 * a/380000 for c, a in user_alloc.items() if c in prices)

print(f"\n{'='*70}")
print(f"PK RESULT")
print(f"{'='*70}")
print(f"  AI:   {ai_ret:+.2f}%")
print(f"  User: {user_ret:+.2f}%")
diff = user_ret - ai_ret
if diff > 0:
    print(f"  Winner: User (+{diff:.2f}%)")
else:
    print(f"  Winner: AI (+{abs(diff):.2f}%)")
