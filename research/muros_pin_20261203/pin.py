"""Imán de vencimiento (pinning) semanal (03/12/2026). Fijado antes de mirar:
El miércoles, strike con más OI que vence en 0–7 días (cubo «near» del GEX) a ≤ 5 % del precio. ¿El viernes el precio
está más cerca de ese strike que el miércoles? Control: strike «espejo» a la misma distancia al otro lado del precio
(sin imán debería acercarse igual de a menudo). También con GEX del strike positivo frente a negativo."""
import sys, sqlite3
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from swing_lab import data as D, history as H, top10 as T

hz = pd.read_sql("select ticker, day, spot, strike, n_c, n_p from hz", sqlite3.connect("/home/claude/izz/hz.sqlite"))
for c in ("spot", "strike", "n_c", "n_p"): hz[c] = pd.to_numeric(hz[c], errors="coerce")
hz["oi"] = hz.n_c + hz.n_p; hz["dist"] = hz.strike / hz.spot - 1
he, hi = H.load("/home/claude/hc")
px = D.daily_prices(D.load_eod("/x", None, he), D.load_intraday("/x", None, hi))[["ticker", "date", "close"]].dropna()
C = px.set_index(["ticker", "date"]).close
cal = sorted(px.date.unique()); dts = pd.to_datetime(pd.Series(cal))
fri = [d for d, t in zip(cal, dts) if t.dayofweek == 4]
rows = []
for f in fri:
    i = cal.index(f); wed = cal[i - 2] if i >= 2 else None
    if wed is None or pd.Timestamp(wed).dayofweek != 2: continue
    w = hz[(hz.day == wed) & (hz.dist.abs() <= 0.05) & (hz.dist.abs() >= 0.005)]
    if w.empty: continue
    top = w.sort_values("oi").groupby("ticker").tail(1)
    tot = hz[hz.day == wed].groupby("ticker").oi.sum()
    for r in top.itertuples():
        p0, p1 = C.get((r.ticker, wed)), C.get((r.ticker, f))
        if p0 is None or p1 is None or not (np.isfinite(p0) and np.isfinite(p1)) or r.oi < 1000: continue
        K, Km = r.strike, 2 * p0 - r.strike
        rows.append(dict(fri=f, ticker=r.ticker, share=r.oi / tot.get(r.ticker, np.nan), dist=abs(K / p0 - 1),
                         closer=abs(p1 - K) < abs(p0 - K), closer_m=abs(p1 - Km) < abs(p0 - Km),
                         d_rel=(abs(p1 - K) - abs(p0 - K)) / p0, d_rel_m=(abs(p1 - Km) - abs(p0 - Km)) / p0))
R = pd.DataFrame(rows)
print(f"{len(R)} casos en {R.fri.nunique()} viernes")
for lab, e in (("todos", R), ("OI concentrado (strike ≥ 15 % del OI corto)", R[R.share >= 0.15]),
               ("muy cerca (≤ 2 %)", R[R.dist <= 0.02])):
    d = e.groupby("fri").apply(lambda x: (x.d_rel - x.d_rel_m).mean())
    print(f"{lab:<44} n={len(e):>5} | se acerca al strike {e.closer.mean():.0%} vs al espejo {e.closer_m.mean():.0%} | "
          f"acercamiento extra {-d.mean()*100:.2f}% del precio (t {-T.nw_t(d.values, 1):.1f}, viernes a favor {(d < 0).mean():.0%} de {len(d)})")
