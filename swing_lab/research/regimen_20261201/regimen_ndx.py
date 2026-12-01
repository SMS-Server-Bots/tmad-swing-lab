"""Reglas fijadas (R4 y R7) en el índice Nasdaq-100 (I:NDX, Massive) 02/2023–11/2026: más historia, incluido el
periodo anterior a la muestra de acciones (antes de 07/2025), que no se usó para elegir nada.
Entrada en la apertura de t+1, salida al cierre de t+H. Sin costes."""
import numpy as np, pandas as pd
x = pd.read_csv("/home/claude/data/massive/indices_daily.csv.gz")
n = x[x.ticker == "I:NDX"].set_index("date").sort_index()
c, o = n.c, n.o
def nw_t(v, lag):
    v = np.asarray(v, float); v = v[~np.isnan(v)]; m = len(v); e = v - v.mean(); s = e @ e / m
    for l in range(1, lag + 1): s += 2 * (1 - l / (lag + 1)) * (e[l:] @ e[:-l]) / m
    return v.mean() / np.sqrt(s / m)
rows = []
for H in (1, 3, 5):
    f = c.shift(-H) / o.shift(-1) - 1
    rules = {"R4 reversión 5 s": c.pct_change(5) < 0,
             "R7 caída en tendencia": (c > c.rolling(200, min_periods=150).mean()) & (c.pct_change(5) < 0)}
    for name, sig in rules.items():
        ok = f.notna() & c.rolling(200, min_periods=150).mean().notna()
        for per, m in (("2023-09→2025-06 (fuera de la muestra de acciones)", ok & (c.index < "2025-07-01")),
                       ("2025-07→2026-11", ok & (c.index >= "2025-07-01")), ("todo", ok)):
            s, y = sig[m], f[m]
            pos = np.where(s, 1, -1) * y
            rows.append(dict(regla=name, H=H, periodo=per, dias=int(m.sum()), largo_pct=y[s].mean() * 100,
                             corto_pct=y[~s].mean() * 100, estrategia_pct=pos.mean() * 100, t=nw_t(pos.values, H),
                             siempre_largo_pct=y.mean() * 100))
pd.set_option("display.width", 220)
print(pd.DataFrame(rows).round(3).to_string(index=False))
