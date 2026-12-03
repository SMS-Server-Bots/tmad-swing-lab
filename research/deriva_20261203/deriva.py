"""Deriva tras un día de reacción fuerte con volumen (resultados/noticias) — 2 años de Massive (11/2024–11/2026).
Fijado ANTES de mirar (anomalía conocida: «post-earnings announcement drift»):
  Evento: movimiento del día ≥ 3σ (σ diaria de los 60 días previos) con volumen ≥ 3× la media de 20 días.
  Filtros: precio previo ≥ 5 $, volumen medio en dólares de 20 días ≥ 10 M$, ≥ 60 días de historia.
  Entrada: CIERRE del día de reacción (ya se sabe todo). Salidas a 5, 20, 40 y 60 sesiones.
  Medida: exceso sobre la media de todos los valores líquidos en la misma ventana, a favor del movimiento.
  Subgrupos fijados: cierre fuerte (en el 30 % alto del rango del día) frente a débil; hueco que aguanta (cierre ≥ apertura).
"""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from swing_lab import top10 as T

m = pd.read_pickle("/home/claude/data/massive/all.pkl")
m = m[m.ticker.str.fullmatch(r"[A-Z]{1,5}")]
P = {k: m.pivot(index="date", columns="ticker", values=k).sort_index() for k in ("o", "h", "l", "c", "v")}
C, O, Hh, L, V = P["c"], P["o"], P["h"], P["l"], P["v"]
lr = np.log(C).diff()
sig = lr.rolling(60, min_periods=60).std().shift(1)
dv = (C * V).rolling(20, min_periods=20).mean().shift(1)
vr = V / V.rolling(20, min_periods=20).mean().shift(1)
liq = (C.shift(1) >= 5) & (dv >= 10e6) & sig.notna()
dz = lr / sig
dates = list(C.index); n = len(dates)
fwd = {h: (C.shift(-h) / C - 1).clip(-0.8, 3) for h in (5, 20, 40, 60)}
mkt = {h: fwd[h].where(liq).mean(axis=1) for h in fwd}         # media del universo líquido en la misma ventana
ev = []
for sgn, cond in ((1, (dz >= 3) & (vr >= 3) & liq), (-1, (dz <= -3) & (vr >= 3) & liq)):
    st = cond.stack(); st = st[st]
    for (d, t) in st.index:
        rng = Hh.at[d, t] - L.at[d, t]
        cl = (C.at[d, t] - L.at[d, t]) / rng if rng > 0 else 0.5
        row = dict(date=d, ticker=t, side="SUBE" if sgn > 0 else "BAJA", z=dz.at[d, t], vr=vr.at[d, t],
                   strong=(cl >= 0.7) if sgn > 0 else (cl <= 0.3), held=(C.at[d, t] >= O.at[d, t]) if sgn > 0 else (C.at[d, t] <= O.at[d, t]))
        for h in fwd:
            r = fwd[h].at[d, t]
            row[f"x{h}"] = sgn * (r - mkt[h].at[d]) if np.isfinite(r) else np.nan
            if h in (20, 60) and np.isfinite(r):
                i = dates.index(d)
                if i + h < n:
                    path = C[t].iloc[i:i + h + 1].values / C.at[d, t] - 1
                    s = sig.at[d, t] * np.sqrt(h)
                    row[f"mv{h}"] = float(np.nanmax(sgn * path) >= s)
        ev.append(row)
E = pd.DataFrame(ev); E["year"] = np.where(E.date < "2025-11-25", "dic24–nov25", "dic25–nov26")
E.to_pickle("/tmp/deriva_E.pkl")
print(f"{len(E):,} eventos ({(E.side=='SUBE').sum():,} subidas, {(E.side=='BAJA').sum():,} bajadas), {E.date.min()} → {E.date.max()}")

def wk_t(e, col, lag):
    w = e.dropna(subset=[col]).assign(wk=lambda x: pd.to_datetime(x.date).dt.to_period("W")).groupby("wk")[col].mean()
    return w.mean(), T.nw_t(w.values, lag), len(w)

def show(e, lab):
    out = [f"{lab:<38} n={len(e):>5}"]
    for h, lag in ((5, 1), (20, 4), (40, 8), (60, 12)):
        mu, t, nw = wk_t(e, f"x{h}", lag)
        out.append(f"{h}d {mu*100:+.2f}% (t {t:+.1f})")
    out.append(f"| ≥1σ a 20d {e.mv20.mean():.0%}, a 60d {e.mv60.mean():.0%}")
    print("  ".join(out))

for side in ("SUBE", "BAJA"):
    e = E[E.side == side]
    print(f"\n== Reacción que {side} (exceso a favor de la reacción, t por semanas con Newey-West) ==")
    show(e, "todas")
    for y in ("dic24–nov25", "dic25–nov26"): show(e[e.year == y], f"  {y}")
    show(e[e.strong], "cierre fuerte"); show(e[~e.strong], "cierre débil")
    show(e[e.held], "el hueco aguanta en el día"); show(e[~e.held], "se devuelve en el día")
    show(e[e.z >= 6] if side == "SUBE" else e[e.z <= -6], "reacción enorme (≥ 6σ)")
# base para el criterio de opciones: cualquier valor líquido en un día cualquiera
smp = dates[60:n - 60:5]; b20, b60 = [], []
for d in smp:
    i = dates.index(d); ok = liq.loc[d]
    for h, b in ((20, b20), (60, b60)):
        path = C.iloc[i:i + h + 1].loc[:, ok] / C.loc[d, ok] - 1; s = sig.loc[d, ok] * np.sqrt(h)
        b.append(((path.max() >= s).mean(), ((-path).max() >= s).mean()))
b20, b60 = np.nanmean(np.array(b20), 0), np.nanmean(np.array(b60), 0)
print(f"\nBase ≥1σ a favor (valor líquido cualquiera): sube {b20[0]:.0%} a 20d / {b60[0]:.0%} a 60d | baja {b20[1]:.0%} / {b60[1]:.0%}")
