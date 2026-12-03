import sys; sys.path.insert(0,".")
import numpy as np, pandas as pd
from scipy.stats import spearmanr
from swing_lab import data as D, history as H, labels as LB, top10 as T
from swing_lab.store import build
he,hi=H.load("/home/claude/hc"); eod=D.load_eod("/x",None,he); intra=D.load_intraday("/x",None,hi)
px=D.daily_prices(eod,intra); s=build(eod); L=LB.add_labels(s,px)
U=s[T.universe(s)].merge(L,on=["ticker","trade_date"]); U=U[U.long_R.notna()&U.short_R.notna()].copy()
for sd in ("long","short"): U[f"{sd}_X"]=U[f"{sd}_R"]-U.groupby("trade_date")[f"{sd}_R"].transform("mean")
U=U[U.trade_date>=sorted(U.trade_date.unique())[25]]
for f in ("atr10",):
    for sd in ("long","short"):
        ic=U.groupby("trade_date").apply(lambda g: spearmanr(g[f],g[f"{sd}_X"]).statistic)
        print(f, sd, round(ic.mean(),3), round(T.nw_t(ic.values,5),2))
print("corr long_X vs short_X:", round(U[["long_X","short_X"]].corr().iloc[0,1],3))
print("R medio por quintil de atr10 (largo, corto):")
U["q"]=U.groupby("trade_date").atr10.transform(lambda x: pd.qcut(x.rank(method="first"),5,labels=False))
print(U.groupby("q")[["long_R","short_R","long_X","short_X"]].mean().round(3))
