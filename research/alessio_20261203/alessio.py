"""Publicaciones direccionales de @AlessioTMAD (ago–dic 2026) frente a lo que pasó después y frente a los casos
parecidos que no publicó. Recogidas del buscador de X (tuits con ticker y la palabra call/put/surge/GEX/flow…).
CALL = lectura alcista, PUT = bajista. Entrada: cierre del día de la publicación (después de publicarla) o del siguiente
si se publicó tras el cierre. Sin costes."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from swing_lab import data as D, history as H, top10 as T

raw = open("research/alessio_20261203/posts_raw.txt").read().strip().split(";")
P = []
for r in raw + ["2026-12-02T15 $CIBR CALL"]:
    dt, tks, side = r.split(" ")
    if side not in ("CALL", "PUT"): continue
    for tk in tks.split(","):
        P.append(dict(dt=dt, ticker=tk.strip("$"), side=side))
P = pd.DataFrame(P).drop_duplicates()
he, hi = H.load("/home/claude/hc")
eod = D.load_eod("/x", None, he)
px = D.daily_prices(eod, D.load_intraday("/x", None, hi))[["ticker", "date", "close"]].dropna()
m = pd.read_pickle("/home/claude/data/massive/all.pkl").rename(columns={"date": "day"})
m = m[["ticker", "day", "c"]].rename(columns={"day": "date", "c": "close"}); m["date"] = m.date.astype(str)
allpx = pd.concat([m[m.date >= "2026-06-01"], px]).drop_duplicates(["ticker", "date"], keep="last")
cal = sorted(px.date.unique()); cal = sorted(set(cal) | set(allpx[allpx.ticker == "SPY"].date))
W = allpx.pivot(index="date", columns="ticker", values="close").reindex(cal)
sig = np.log(W).diff().rolling(20, min_periods=10).std().shift(1)
pos = {d: i for i, d in enumerate(cal)}

def entry_idx(dt):
    d, h = dt[:10], int(dt[11:13])
    nxt = [c for c in cal if c > d] ; same = [c for c in cal if c >= d]
    if not same: return None
    e = same[0] if (same[0] > d or h < 21) else (nxt[0] if nxt else None)
    return pos.get(e)

rows = []
for r in P.itertuples():
    i = entry_idx(r.dt); sg = 1 if r.side == "CALL" else -1
    if i is None or r.ticker not in W: rows.append(dict(**r._asdict(), ok=False)); continue
    p0 = W[r.ticker].iloc[i]; out = dict(**r._asdict(), ok=np.isfinite(p0), entry=cal[i])
    for h in (5, 20):
        if i + h < len(cal) and np.isfinite(p0):
            p1 = W[r.ticker].iloc[i + h]; s1 = W["SPY"].iloc[i + h] / W["SPY"].iloc[i] - 1
            out[f"r{h}"] = sg * (p1 / p0 - 1); out[f"x{h}"] = sg * (p1 / p0 - 1 - (s1 if r.ticker != "SPY" else 0))
    if i + 20 < len(cal) and np.isfinite(p0):
        path = W[r.ticker].iloc[i:i + 21].values / p0 - 1; s = sig[r.ticker].iloc[i] * np.sqrt(20)
        out["moved"] = float(np.nanmax(sg * path) >= s) if np.isfinite(s) else np.nan
        # base del propio valor: mismo criterio en todos los días del periodo
        b = []
        for j in range(20, len(cal) - 20):
            q0 = W[r.ticker].iloc[j]; sj = sig[r.ticker].iloc[j] * np.sqrt(20)
            if np.isfinite(q0) and np.isfinite(sj): b.append(np.nanmax(sg * (W[r.ticker].iloc[j:j + 21].values / q0 - 1)) >= sj)
        out["base_moved"] = np.mean(b) if b else np.nan
    rows.append(out)
R = pd.DataFrame(rows)
R.to_csv("research/alessio_20261203/publicaciones.csv", index=False)
print(f"{len(P)} publicaciones direccionales; con precio {R.ok.sum()}; sin datos: {sorted(R[~R.ok.fillna(False)].ticker.unique())}")
pd.set_option("display.width", 200)
for lab, e in (("TODAS", R), ("CALL", R[R.side == "CALL"]), ("PUT", R[R.side == "PUT"])):
    e5, e20 = e.dropna(subset=["r5"]), e.dropna(subset=["r20"])
    print(f"{lab:<5} 5 sesiones: n {len(e5)} acierto {(e5.r5 > 0).mean():.0%} media {e5.r5.mean()*100:+.2f}% (vs SPY {e5.x5.mean()*100:+.2f}%) | "
          f"20 sesiones: n {len(e20)} acierto {(e20.r20 > 0).mean():.0%} media {e20.r20.mean()*100:+.2f}% (vs SPY {e20.x20.mean()*100:+.2f}%) | "
          f"se mueve ≥1σ {e20.moved.mean():.0%} vs base del propio valor {e20.base_moved.mean():.0%}")
print("\n", R[["dt", "ticker", "side", "entry", "r5", "r20", "moved"]].round(3).to_string(index=False))

# ---- Depuración y comparación con los casos parecidos que NO publicó
R = R[~R.ticker.isin(["ITA"])]          # ITA: salto de precio erróneo en los datos (−67 %)
from scipy import stats
print("\nSin ITA (dato erróneo):")
for lab, e in (("CALL", R[R.side == "CALL"]), ("PUT", R[R.side == "PUT"])):
    for h in (5, 20):
        x = e[f"x{h}"].dropna()
        print(f"  {lab} {h:>2} sesiones: n {len(x)} acierto {(e[f'r{h}'].dropna() > 0).mean():.0%} | frente al SPY {x.mean()*100:+.2f}% "
              f"(t simple {stats.ttest_1samp(x, 0).statistic:+.1f}; las publicaciones se solapan, el t real es menor)")
s = eod[["ticker", "trade_date", "otm_call_volume_z", "otm_put_volume_z"]].copy()
for c in ("otm_call_volume_z", "otm_put_volume_z"): s[c] = pd.to_numeric(s[c], errors="coerce")
print("\nMismo día, todos los valores del Scanner con el mismo SURGE (z ≥ 2) que no publicó, frente a lo que publicó:")
for side, zc, sg in (("CALL", "otm_call_volume_z", 1), ("PUT", "otm_put_volume_z", -1)):
    pub, oth = [], []
    for r in R[(R.side == side)].dropna(subset=["r20"]).itertuples():
        i = pos[r.entry]; prevd = cal[i - 1]
        cand = s[(s.trade_date.isin([r.entry, prevd])) & (s[zc] >= 2) & (s.ticker != r.ticker)].ticker.unique()
        rr = [sg * (W[t].iloc[i + 20] / W[t].iloc[i] - 1) for t in cand if t in W and np.isfinite(W[t].iloc[i]) and np.isfinite(W[t].iloc[i + 20])]
        rr = [v for v in rr if abs(v) < 0.6]
        if rr: pub.append(r.r20); oth.append(np.mean(rr))
    print(f"  {side}: {len(pub)} publicaciones | publicadas {np.mean(pub)*100:+.2f}% a 20 sesiones | mismo surge no publicado {np.mean(oth)*100:+.2f}% "
          f"| publicadas mejor en {np.mean(np.array(pub) > np.array(oth)):.0%} de los casos")
