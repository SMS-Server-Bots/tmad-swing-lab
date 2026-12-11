"""«Subirse a la ola» (Raul, 11/12 12:24): de los arranques de arranque_objetivo.py / arranque_horario.py, quedarse con los
que van en la MISMA dirección que el mercado. Ola del mercado (fijado antes): (a) SPY sobre/bajo su media de 20;
(b) SPY 5 días arriba/abajo; (c) las dos a la vez; (d) además, mercado alcista tranquilo para los largos."""
import glob, sys
import numpy as np, pandas as pd
sys.path.insert(0, "/home/claude/tmad-swing-lab")
from swing_lab.gex_strike_track import nw_t
m = pd.concat([pd.read_pickle("/home/claude/data/massive/all.pkl")[["date", "ticker", "c"]]] +
              [pd.read_csv(f, usecols=["date", "ticker", "c"]) for f in glob.glob("/tmp/mdtest/grouped_daily_2026-1[12].csv.gz")])
s = m[m.ticker == "SPY"].drop_duplicates("date", keep="last").set_index("date").c.sort_index()
v20 = np.log(s).diff().rolling(20).std()
mk = pd.DataFrame({"t20": np.sign(s - s.rolling(20).mean()), "t5": np.sign(s / s.shift(5) - 1),
                   "calma": (s > s.rolling(50).mean()) & (v20 < v20.rolling(250, min_periods=120).median())})
def line(g, et):
    if len(g) < 30: return f"    {et:<48} n {len(g):>5} (pocas)"
    by = g.groupby("S").ret.mean()
    return f"    {et:<48} n {len(g):>5} | media {g.ret.mean()*100:+.2f} % (t {nw_t(by.values, 5):+.1f}) | gana {(g.ret>0).mean()*100:.0f} %"
for fn, et in (("arranque_objetivo.csv.gz", "18 MESES (barras diarias)"), ("arranque_horario.csv.gz", "96 SESIONES (recorrido horario)")):
    X = pd.read_csv(fn)
    if "grp" in X.columns: X = X[(X.grp == "mueven")]
    X = X.join(mk, on="S")
    print(f"\n{et}")
    for (lim, mode), g in X.groupby(["lim", X["mode"] if "mode" in X.columns else pd.Series("—", index=X.index)]):
        print(f"  límite {lim} {mode}")
        print(line(g, "todos los arranques"))
        print(line(g[g.side == g.t20], "a favor de la ola (SPY vs media 20)"))
        print(line(g[g.side != g.t20], "en contra de la ola (media 20)"))
        print(line(g[(g.side == g.t20) & (g.side == g.t5)], "a favor (media 20 Y últimos 5 días)"))
        print(line(g[(g.side > 0) & (g.t20 > 0) & g.calma], "largos con ola alcista y mercado tranquilo"))
        print(line(g[(g.side < 0) & (g.t20 < 0)], "cortos con ola bajista"))
