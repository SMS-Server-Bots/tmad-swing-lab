"""¿La dirección de la primera hora anticipa el resto del movimiento en los valores que más se van a mover? 10/12/2026.
Candidatos (cierre de t): decil superior de ATR10 % del universo con opciones y líquido (los de MOVE_TREND / detector).
Día t+1: apertura (Massive) y foto intradía del Scanner de las ~10:37 ET (primera hora). Dirección = signo de
(foto 10:37 / apertura − 1). Entrada al precio de la foto de las 10:37 EN esa dirección; resultado al cierre de t+1,
t+3, t+5 y t+7 (sesiones contadas desde t+1). Exceso = resultado − beta(60 d) × SPY en la misma ventana y dirección.
Fijado antes de mirar: grupos por fuerza del arranque (|movimiento 1ª hora| en ATR), a favor/en contra del SPY
(su media 20 y su propia primera hora). 93 sesiones intradía (22/07–03/12/2026); t por día (Newey-West)."""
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
C = P["c"]; cal = list(C.index); pos = {d: i for i, d in enumerate(cal)}
liq = (C >= 5) & ((C * P["v"]).rolling(20, min_periods=10).mean() >= 10e6)
atr = ((P["h"] - P["l"]) / C * 100).rolling(10, min_periods=5).mean()
lr = np.log(C).diff()
beta = lr.rolling(60, min_periods=40).cov(lr["SPY"]).div(lr["SPY"].rolling(60, min_periods=40).var(), axis=0)
spy20 = C["SPY"].rolling(20).mean()

I = pd.read_sql("select ticker, captured_at_utc, current_price from px", sqlite3.connect("/home/claude/hc/intra.sqlite"))
I["ts"] = pd.to_datetime(I.captured_at_utc, utc=True).dt.tz_convert("America/New_York")
I["date"] = I.ts.dt.date.astype(str); I["mm"] = I.ts.dt.hour * 60 + I.ts.dt.minute
I = I[(I.mm >= 10 * 60 + 20) & (I.mm <= 11 * 60) & I.current_price.notna() & (I.current_price > 0)]
I = I.sort_values("mm").drop_duplicates(["ticker", "date"], keep="first")
p1 = I.pivot(index="date", columns="ticker", values="current_price")
print("sesiones con foto de la 1ª hora:", p1.shape[0])

recs = []
for d1 in p1.index:
    if d1 not in pos: continue
    i1 = pos[d1]; i0 = i1 - 1
    if i0 < 60: continue
    t0 = cal[i0]
    a = atr.loc[t0]; ok = liq.loc[t0] & a.notna() & (a <= 25)
    ok["SPY"] = False
    if ok.sum() < 100: continue
    cut = a[ok].quantile(0.9)
    sp_o, sp_1 = P["o"].at[d1, "SPY"], p1.at[d1, "SPY"] if "SPY" in p1.columns else np.nan
    sp_dir = np.sign(sp_1 / sp_o - 1) if np.isfinite(sp_1) else np.nan
    trend = 1 if C.at[t0, "SPY"] > spy20.loc[t0] else -1
    for t in a[ok].index:
        if t not in p1.columns: continue
        o, x1 = P["o"].at[d1, t], p1.at[d1, t]
        if not (np.isfinite(o) and np.isfinite(x1)) or o <= 0: continue
        r1 = x1 / o - 1
        hh, ll = P["h"].at[d1, t], P["l"].at[d1, t]
        # coherencia: la foto debe caer dentro del rango del día de Massive (si no, precio desfasado o erróneo)
        if r1 == 0 or not (np.isfinite(hh) and ll * 0.995 <= x1 <= hh * 1.005): continue
        dr = np.sign(r1)
        rec = dict(S=d1, ticker=t, top=bool(a[t] >= cut), atr=a[t], r1=r1, z1=r1 / (a[t] / 100), dir=dr,
                   con_tend=dr == trend, con_spy=dr == sp_dir, b=float(np.clip(beta.at[t0, t], 0, 4)) if np.isfinite(beta.at[t0, t]) else 1.5)
        for h in (1, 3, 5, 7):
            j = i1 + h - 1
            if j >= len(cal): rec[f"r{h}"] = np.nan; rec[f"x{h}"] = np.nan; continue
            cx, sx = C.at[cal[j], t], C.at[cal[j], "SPY"]
            if not np.isfinite(cx) or not np.isfinite(sp_1): rec[f"r{h}"] = np.nan; rec[f"x{h}"] = np.nan; continue
            rr = dr * (cx / x1 - 1) - 0.002
            rec[f"r{h}"] = rr; rec[f"x{h}"] = rr - rec["b"] * dr * (sx / sp_1 - 1)
        recs.append(rec)
X = pd.DataFrame(recs)
X.to_csv("/home/claude/tmad-swing-lab/research/lista_eod_20261210/primera_hora.csv.gz", index=False)
print("valor-días:", len(X), "| del decil alto:", int(X.top.sum()), "| sesiones:", X.S.nunique())

def line(g, et):
    out = [f"{et:<46} n {len(g):>6}"]
    for h in (1, 3, 5, 7):
        x = g[g[f"x{h}"].notna()]
        by = x.groupby("S")[f"x{h}"].mean()
        out.append(f"{h}d {x[f'r{h}'].mean()*100:+5.2f}/{x[f'x{h}'].mean()*100:+5.2f} (t {nw_t(by.values, max(h-1,1)):+.1f})")
    return " | ".join(out)

print("\nSeguir la dirección de la 1ª hora: resultado / exceso sobre beta×SPY, en % por operación (entrada 10:37 ET)")
T = X[X.top]; R = X[~X.top]
print(line(T, "decil alto (los que más se mueven)"))
print(line(R, "resto del universo (referencia)"))
for lo, hi in ((0, 0.25), (0.25, 0.5), (0.5, 1), (1, 99)):
    g = T[(T.z1.abs() >= lo) & (T.z1.abs() < hi)]
    print(line(g, f"  arranque {lo}–{hi} ATR"))
print(line(T[T.dir > 0], "  arranque al alza"))
print(line(T[T.dir < 0], "  arranque a la baja"))
print(line(T[T.con_tend], "  a favor de la tendencia del SPY (media 20)"))
print(line(T[~T.con_tend], "  en contra de la tendencia del SPY"))
print(line(T[T.con_spy == True], "  igual que la 1ª hora del SPY"))
print(line(T[T.con_spy == False], "  contraria a la 1ª hora del SPY"))
g = T[(T.z1.abs() >= 0.5) & T.con_tend]
print(line(g, "  arranque ≥ 0,5 ATR y a favor de la tendencia"))
g = T[(T.z1.abs() >= 0.5) & ~T.con_spy.astype(bool)]
print(line(g, "  arranque ≥ 0,5 ATR y contra el SPY del día"))
