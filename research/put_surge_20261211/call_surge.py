"""Espejo con CALL SURGE (otm_call_volume_z ≥ 2): mismos grupos y medidas que sin_movimiento.py, sobre valor_dias.csv.gz.
Positivo = el valor lo hace MEJOR que el mercado (beta × SPY)."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, "/home/claude/tmad-swing-lab")
from swing_lab.gex_strike_track import nw_t
X = pd.read_csv("valor_dias.csv.gz")
X["sube5"] = X.r5 >= 2 * X.sig * np.sqrt(5)
def line(g, et):
    out = [f"{et:<50} n {len(g):>6}"]
    for h in (1, 3, 5, 10):
        x = g[g[f"x{h}"].notna()]; by = x.groupby("d")[f"x{h}"].mean()
        out.append(f"{h}d {x[f'x{h}'].mean()*100:+5.2f} % (t {nw_t(by.values, max(h-1,1)):+.1f})")
    y = g[g.r5.notna()]
    out.append(f"magnitud {y.mag5.mean():.2f} | sube ≥2σ {y.sube5.mean()*100:4.1f} % | cae ≥2σ {y.caida5.mean()*100:4.1f} %")
    return " | ".join(out)
print(line(X[X.cz < 2], "referencia (sin call surge)"))
sm = (X.cz >= 2) & (X.z0.abs() < 0.5)
print(line(X[sm], "CALL SURGE SIN movimiento"))
print(line(X[sm & ~X.res], "   … sin resultados en 7 días"))
print(line(X[sm & X.res], "   … con resultados en 7 días"))
print(line(X[(X.cz >= 3) & (X.z0.abs() < 0.5)], "   … con z ≥ 3"))
print(line(X[sm & (X.pz < 1)], "   … y puts sin surge (pz < 1)"))
print(line(X[(X.cz >= 2) & (X.z0 >= 1)], "CALL SURGE tras SUBIDA (≥ +1σ)"))
print(line(X[(X.cz >= 2) & (X.z0 <= -1)], "CALL SURGE tras CAÍDA (≤ −1σ)"))
print(line(X[(X.cz >= 2) & (X.pz >= 2)], "calls Y puts en surge a la vez"))
g = X[(X.cz >= 3) & (X.z0.abs() < 0.5)].copy(); g["mes"] = g.d.str[:7]
print("\nCALL SURGE z ≥ 3 sin movimiento por mes (exceso 3d):", (g.groupby("mes").x3.mean() * 100).round(2).to_dict(), g.groupby("mes").size().to_dict())
