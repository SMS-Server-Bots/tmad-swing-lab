"""Confirmación con 18 meses (barras diarias) del giro visto en la primera hora (81 sesiones intradía):
en los valores que más se mueven (decil alto de ATR del día anterior), cuando el día t se mueve A FAVOR de la tendencia
del SPY (media 20), ¿se da la vuelta en los 3–5 días siguientes?
Versión EOD (operable con una lista de cierre): señal al cierre de t; entrada al cierre de t (o apertura de t+1) en
contra del movimiento del día; salida al cierre de t+3 / t+5. Exceso = resultado − beta(60 d) × SPY. Coste 0,2 %.
Grupos fijados antes: fuerza del día (en σ propias), volumen, a favor / en contra de la tendencia; por trimestre."""
import sys, glob, sqlite3
import numpy as np, pandas as pd
sys.path.insert(0, "/home/claude/tmad-swing-lab")
from swing_lab.gex_strike_track import nw_t

m = pd.read_pickle("/home/claude/data/massive/all.pkl")[["date", "ticker", "o", "h", "l", "c", "v"]]
ex = pd.concat(pd.read_csv(f, usecols=["date", "ticker", "o", "h", "l", "c", "v"]) for f in glob.glob("/tmp/labtest2/massive/grouped_daily_2026-1[12].csv.gz"))
m = pd.concat([m, ex]).drop_duplicates(["date", "ticker"], keep="last")
UNI = {r[0] for r in sqlite3.connect("/home/claude/hc/eod.sqlite").execute("select distinct ticker from snap")}
m = m[m.ticker.isin(UNI | {"SPY"})]
P = {k: m.pivot(index="date", columns="ticker", values=k).sort_index() for k in ("o", "h", "l", "c", "v")}
C, O, V = P["c"], P["o"], P["v"]; cal = list(C.index)
liq = (C >= 5) & ((C * V).rolling(20, min_periods=10).mean() >= 10e6)
atr = ((P["h"] - P["l"]) / C * 100).rolling(10, min_periods=5).mean()
lr = np.log(C).diff()
beta = (lr.rolling(60, min_periods=40).cov(lr["SPY"]).div(lr["SPY"].rolling(60, min_periods=40).var(), axis=0)).clip(0, 4)
sig = lr.rolling(20).std().shift(1)
spy20 = C["SPY"].rolling(20).mean()
vr = V / V.rolling(20).mean().shift(1)
oc = C / O - 1                       # movimiento del día (apertura → cierre)
cc = C / C.shift(1) - 1              # cierre → cierre

recs = []
for i in range(80, len(cal) - 1):
    t0, t1 = cal[i - 1], cal[i]      # decil con el ATR del día anterior; el día de la señal es t1
    a = atr.loc[t0]; ok = liq.loc[t0] & a.notna() & (a <= 25); ok["SPY"] = False
    if ok.sum() < 100: continue
    cut = a[ok].quantile(0.9); sel = a[ok][a[ok] >= cut].index
    trend = 1 if C.at[t0, "SPY"] > spy20.loc[t0] else -1
    for t in sel:
        r_oc, r_cc = oc.at[t1, t], cc.at[t1, t]
        if not (np.isfinite(r_oc) and np.isfinite(r_cc)) or r_cc == 0: continue
        d = np.sign(r_cc)
        rec = dict(S=t1, ticker=t, d=d, con=d == trend, z=r_cc / sig.at[t1, t] if sig.at[t1, t] > 0 else np.nan,
                   oc_mismo=np.sign(r_oc) == d, vr=vr.at[t1, t], b=beta.at[t0, t] if np.isfinite(beta.at[t0, t]) else 1.5)
        for h in (3, 5):
            j = i + h
            if j >= len(cal): rec[f"f{h}"] = np.nan; continue
            c0, ch = C.at[t1, t], C.at[cal[j], t]
            s0, sh = C.at[t1, "SPY"], C.at[cal[j], "SPY"]
            fr = -d * (ch / c0 - 1) - 0.002                     # en contra del movimiento del día, desde el cierre
            rec[f"f{h}"] = fr - rec["b"] * (-d) * (sh / s0 - 1)  # exceso sobre beta × SPY en la misma dirección
        recs.append(rec)
X = pd.DataFrame(recs); X["tri"] = pd.PeriodIndex(X.S, freq="Q").astype(str)
X.to_csv("/home/claude/tmad-swing-lab/research/lista_eod_20261210/giro_18m.csv.gz", index=False)

def line(g, et):
    out = [f"{et:<50} n {len(g):>6}"]
    for h in (3, 5):
        x = g[g[f"f{h}"].notna()]; by = x.groupby("S")[f"f{h}"].mean()
        out.append(f"{h}d {x[f'f{h}'].mean()*100:+5.2f} % (t {nw_t(by.values, h-1):+.1f}, {int((by>0).sum())}/{len(by)} días +)")
    return " | ".join(out)

print(f"periodo {X.S.min()} – {X.S.max()} | días {X.S.nunique()}")
print("Ir EN CONTRA del movimiento del día (desde el cierre), exceso sobre beta × SPY con costes, decil alto de ATR:")
print(line(X, "todos"))
print(line(X[X.con], "día A FAVOR de la tendencia del SPY"))
print(line(X[~X.con], "día EN CONTRA de la tendencia"))
for lo, hi in ((0, 1), (1, 2), (2, 99)):
    print(line(X[X.con & (X.z.abs() >= lo) & (X.z.abs() < hi)], f"  a favor, día de {lo}–{hi} σ"))
print(line(X[X.con & (X.vr >= 2)], "  a favor y volumen ≥ 2×"))
print(line(X[X.con & (X.d > 0)], "  a favor, subida (mercado alcista)"))
print(line(X[X.con & (X.d < 0)], "  a favor, caída (mercado bajista)"))
print("\nPor trimestre (día a favor de la tendencia):")
for q, g in X[X.con].groupby("tri"):
    print(line(g, f"  {q}"))
