"""Muros del GEX como soporte/resistencia, por eventos (03/12/2026). Fijado antes de mirar:
M1 precio justo encima del muro de puts (0–2 %) → rebota (SUBE)      M2 cierra por debajo del muro de puts (lo rompe) → BAJA
M3 precio justo debajo del muro de calls (0–2 %) → se frena (BAJA)   M4 cierra por encima del muro de calls (lo rompe) → SUBE
Cada uno con GEX total positivo y negativo por separado (con GEX positivo los muros deberían aguantar más).
Medidas: exceso a 5 sesiones a favor y P(sube/baja ≥ 1σ en 20 cierres) frente a la base del día."""
import sys, io, contextlib
import numpy as np, pandas as pd
sys.path.insert(0, ".")
src = open("research/barrido_20261203/barrido.py").read().split("res = []")[0]
with contextlib.redirect_stdout(io.StringIO()):
    exec(src)
X = X.sort_values(["ticker", "day"])
X["dn20"] = X.up20 - X.dir20
X["UP"], X["DN"] = (X.up20 >= 1).astype(float), (X.dn20 >= 1).astype(float)
X.loc[X.up20.isna(), ["UP", "DN"]] = np.nan
g = X.groupby("ticker")
X["pw_prev"], X["cw_prev"] = g.put_wall_pct.shift(1), g.call_wall_pct.shift(1)
pw, cw = X.put_wall_pct, X.call_wall_pct          # % del muro respecto al precio (− = por debajo)
EV = {"M1 justo encima del muro de puts → SUBE": ((pw <= 0) & (pw >= -2), 1),
      "M2 rompe el muro de puts → BAJA": ((pw > 0) & (X.pw_prev <= 0), -1),
      "M3 justo debajo del muro de calls → BAJA": ((cw >= 0) & (cw <= 2), -1),
      "M4 rompe el muro de calls → SUBE": ((cw < 0) & (X.cw_prev >= 0), 1)}
bU, bD = X.groupby("day").UP.mean(), X.groupby("day").DN.mean()
print(f"panel {len(X):,}; mitad {half}")
for lab, (msk, sg) in EV.items():
    for gl, gm in (("todos", X.gex_sign == X.gex_sign), ("GEX>0", X.gex_sign > 0), ("GEX<0", X.gex_sign < 0)):
        e = X[msk.fillna(False) & gm.fillna(False)]
        if len(e) < 40: continue
        tgt, base = ("UP", bU) if sg > 0 else ("DN", bD)
        y = e.dropna(subset=[tgt]); d = y.groupby("day")[tgt].mean() - base.reindex(y.groupby("day").size().index)
        r = (sg * e.groupby("day").r5.mean()).dropna()
        print(f"{lab:<42} {gl:<6} n={len(e):>5} | {tgt} {y[tgt].mean():.0%} (dif {d.mean()*100:+.1f} pts; mitades "
              f"{d[d.index < half].mean()*100:+.1f}/{d[d.index >= half].mean()*100:+.1f}) | exceso 5d {r.mean()*100:+.2f}% "
              f"(t {T.nw_t(r.values, 5):+.1f}; mitades {r[r.index < half].mean()*100:+.2f}/{r[r.index >= half].mean()*100:+.2f})")
