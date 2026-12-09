"""Seguir en mercado alcista tranquilo y girar fuera de él (régimen fijado de antemano: SPY > media 50 y vol 20 d < mediana 250)."""
import sys, glob
import numpy as np, pandas as pd
sys.path.insert(0, "/home/claude/tmad-swing-lab")
from swing_lab.gex_strike_track import nw_t
m = pd.read_pickle("/home/claude/data/massive/all.pkl"); m = m[m.ticker == "SPY"][["date", "c"]]
ex = pd.concat(pd.read_csv(f, usecols=["date", "ticker", "c"]) for f in glob.glob("/tmp/labtest2/massive/grouped_daily_2026-1[12].csv.gz"))
s = pd.concat([m, ex[ex.ticker == "SPY"][["date", "c"]]]).drop_duplicates("date", keep="last").set_index("date").c.sort_index()
r = np.log(s).diff(); v20 = r.rolling(20).std(); med = v20.rolling(250, min_periods=120).median()
calma = ((s > s.rolling(50).mean()) & (v20 < med))
X = pd.read_csv("giro_18m.csv.gz"); X["calma"] = X.S.map(calma)
for et, g in (("todos los del decil", X), ("día a favor de la tendencia", X[X.con])):
    for h in (3, 5):
        f = g[f"f{h}"]; follow = -f - 0.004
        g = g.assign(seg=-f - 0.004)
        for c, gg in g.groupby("calma"):
            d = gg.groupby("S")[f"f{h}"].mean(); dd = gg.groupby("S").seg.mean()
            print(f"{et:<28} {h}d | {'tranquilo' if c else 'no tranquilo':<12} | girar {d.mean()*100:+.2f} % (t {nw_t(d.values,h-1):+.1f}) | seguir {dd.mean()*100:+.2f} % (t {nw_t(dd.values,h-1):+.1f}) | días {len(d)}")

print("\nRegla combinada fijada: SEGUIR en mercado tranquilo, GIRAR fuera (días a favor de la tendencia)")
g = X[X.con].copy()
for h in (3, 5):
    g["st"] = np.where(g.calma, -g[f"f{h}"] - 0.004, g[f"f{h}"])
    d = g.groupby("S").st.mean().dropna()
    half = d.index[len(d) // 2]
    q = pd.PeriodIndex(d.index, freq="Q").astype(str)
    print(f"  {h}d: {d.mean()*100:+.2f} % por operación (t {nw_t(d.values, h-1):+.1f}; {(d>0).mean()*100:.0f} % días +) | "
          f"1ª mitad {d[d.index<half].mean()*100:+.2f} % | 2ª {d[d.index>=half].mean()*100:+.2f} %")
    print("     por trimestre:", (d.groupby(q).mean()*100).round(2).to_dict())
