"""Desempate del orden dentro del día con las fotos horarias del Scanner (09:37–15:37 ET) en sus ~90 sesiones:
mismo experimento que arranque_objetivo.py, pero el recorrido de cada día es apertura → fotos horarias → cierre (sin los
extremos entre fotos). Así se sabe qué llega antes, objetivo o stop, con resolución de una hora."""
import sys, glob, sqlite3
import numpy as np, pandas as pd
sys.path.insert(0, "/home/claude/tmad-swing-lab")
from swing_lab.gex_strike_track import nw_t

m = pd.read_pickle("/home/claude/data/massive/all.pkl")[["date", "ticker", "o", "h", "l", "c", "v"]]
ex = pd.concat(pd.read_csv(f, usecols=["date", "ticker", "o", "h", "l", "c", "v"]) for f in glob.glob("/tmp/mdtest/grouped_daily_2026-1[12].csv.gz"))
m = pd.concat([m, ex]).drop_duplicates(["date", "ticker"], keep="last")
UNI = {r[0] for r in sqlite3.connect("/home/claude/hc/eod.sqlite").execute("select distinct ticker from snap")}
m = m[m.ticker.isin(UNI | {"SPY"})]
P = {k: m.pivot(index="date", columns="ticker", values=k).sort_index() for k in ("o", "h", "l", "c", "v")}
Cdf = P["c"]; cal = list(Cdf.index); pos = {d: i for i, d in enumerate(cal)}
liq = (Cdf >= 5) & ((Cdf * P["v"]).rolling(20, min_periods=10).mean() >= 10e6)
atr = ((P["h"] - P["l"]) / Cdf * 100).rolling(10, min_periods=5).mean()
sig = np.log(Cdf).diff().rolling(20).std()

I = pd.read_sql("select ticker, captured_at_utc, current_price p from px", sqlite3.connect("/home/claude/hc/intra.sqlite"))
I["ts"] = pd.to_datetime(I.captured_at_utc, utc=True).dt.tz_convert("America/New_York")
I["d"] = I.ts.dt.date.astype(str); I["mm"] = I.ts.dt.hour * 60 + I.ts.dt.minute
I = I[(I.mm >= 9 * 60 + 31) & (I.mm <= 16 * 60) & (I.p > 0)].sort_values("mm")
paths = {k: g.p.values for k, g in I.groupby(["ticker", "d"])}
days = sorted(set(I.d) & set(cal))
print("sesiones con fotos horarias:", len(days), days[0], "–", days[-1])

def path(t, d):
    o, c, h, l = P["o"].at[d, t], Cdf.at[d, t], P["h"].at[d, t], P["l"].at[d, t]
    if not np.isfinite(o): return None
    mid = paths.get((t, d))
    if mid is None: return None
    mid = mid[(mid >= l * 0.995) & (mid <= h * 1.005)]               # fotos coherentes con el rango del día
    return np.concatenate([[o], mid, [c]])

recs = []
dset = set(days)
for d0 in days:
    i = pos[d0]
    if i < 60: continue
    a = atr.loc[d0]; ok = liq.loc[d0] & a.notna() & (a <= 25); ok["SPY"] = False
    if ok.sum() < 100: continue
    cut = a[ok].quantile(0.9)
    for t in a[ok][a[ok] >= cut].index:
        ref = Cdf.at[d0, t]
        for lname, Lm in (("5 %", 0.05), ("1σ 5 d", sig.at[d0, t] * np.sqrt(5))):
            if not np.isfinite(Lm): continue
            A = 0.4 * Lm; side = entry = None; res = None; k_used = 0
            seq = []
            for k in range(i + 1, min(i + 16, len(cal))):
                if cal[k] not in dset: break
                p = path(t, cal[k])
                if p is None: break
                seq.append((k, p))
            if not seq: continue
            n_after = 0
            for k, p in seq:
                if side is None and k - i > 5: break
                for x in p:
                    if side is None:
                        if x >= ref * (1 + A): side, entry, ke = 1, x, k
                        elif x <= ref * (1 - A): side, entry, ke = -1, x, k
                        continue
                    if (side > 0 and x >= ref * (1 + Lm)) or (side < 0 and x <= ref * (1 - Lm)): res = side * (x / entry - 1); break
                    if (side > 0 and x <= ref) or (side < 0 and x >= ref): res = side * (x / entry - 1); break
                if res is not None: break
                if side is not None and k - ke >= 9:
                    res = side * (p[-1] / entry - 1); break
            if side is None or res is None: continue
            recs.append(dict(S=d0, t=t, lim=lname, side=side, ret=res - 0.002, L=Lm, gana_obj=res >= (Lm - A) * 0.8))
X = pd.DataFrame(recs)
for lim, g in X.groupby("lim"):
    by = g.groupby("S").ret.mean()
    print(f"límite {lim:<7} | n {len(g):>5} ({g.S.nunique()} días) | media {g.ret.mean()*100:+.2f} % (t {nw_t(by.values, 5):+.1f}) | "
          f"llega al objetivo {g.gana_obj.mean()*100:.0f} % | gana {(g.ret>0).mean()*100:.0f} % | largos {g[g.side>0].ret.mean()*100:+.2f} % cortos {g[g.side<0].ret.mean()*100:+.2f} %")
X.to_csv("/home/claude/tmad-swing-lab/research/lista_eod_20261210/arranque_horario.csv.gz", index=False)
