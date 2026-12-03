"""Huecos de apertura y GEX (03/12/2026). Hipótesis fijadas ANTES de mirar:
H5: con GEX negativo al cierre anterior (o precio por debajo del gamma flip) el hueco CONTINÚA durante la sesión;
    con GEX positivo se devuelve en parte. Medida: continuación = signo(hueco) × (cierre/apertura − 1), en σ diaria.
H6: los movimientos grandes (|día| ≥ 3σ) llevan más «huella previa» de OI nuevo en su dirección que un día cualquiera.
Precios: Massive (apertura/cierre oficiales). GEX y precio de referencia: foto canónica del Scanner del día anterior.
"""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from swing_lab import data as D, history as H, top10 as T
from swing_lab.store import build

he, _ = H.load("/home/claude/hc")
eod = D.load_eod("/x", None, he)
s = build(eod); s = s[T.universe(s)]
m = pd.read_pickle("/home/claude/data/massive/all.pkl").rename(columns={"date": "day"})
m["day"] = m.day.astype(str); m = m.sort_values(["ticker", "day"])
g = m.groupby("ticker")
m["pc"] = g.c.shift(1); m["nc"] = g.c.shift(-1)
m["sig"] = np.log(m.c).groupby(m.ticker).diff().groupby(m.ticker).transform(lambda x: x.rolling(20, min_periods=10).std().shift(1))
m["gap"] = (m.o / m.pc - 1) / m.sig; m["ses"] = (m.c / m.o - 1) / m.sig; m["nxt"] = (m.nc / m.c - 1) / m.sig
m["day_ret"] = (m.c / m.pc - 1) / m.sig
days = sorted(m.day.unique()); prev = {d: days[i - 1] for i, d in enumerate(days) if i}
x = s[["ticker", "trade_date", "total_gex", "gamma_flip", "current_price"]].rename(columns={"trade_date": "pday"})
for c in ("total_gex", "gamma_flip", "current_price"): x[c] = pd.to_numeric(x[c], errors="coerce")
m["pday"] = m.day.map(prev)
X = m.merge(x, on=["ticker", "pday"]).replace([np.inf, -np.inf], np.nan)
X = X[(X.pc >= 3) & X.sig.gt(0)]
X["neg"] = X.total_gex < 0
X["below_flip"] = X.current_price < X.gamma_flip
X["cont"] = np.sign(X.gap) * X.ses
X["cont_next"] = np.sign(X.gap) * X.nxt
dd = sorted(X.day.unique()); half = dd[len(dd) // 2]
print(f"panel: {len(X):,} valor-días, {len(dd)} días ({dd[0]} → {dd[-1]}); GEX negativo {X.neg.mean():.0%}, "
      f"bajo el gamma flip {X.below_flip.mean():.0%}")

def row(e, lab, col="cont"):
    d = e.groupby("day")[col].mean().dropna(); a, b = d[d.index < half], d[d.index >= half]
    return f"{lab:<44} n={len(e):>6}  {d.mean():+.3f}σ (t {T.nw_t(d.values, 1):+.1f}; mitades {a.mean():+.3f}/{b.mean():+.3f})"

print("\nH5 — continuación del hueco durante la sesión (σ diaria; + = sigue, − = se devuelve)")
for k in (1.0, 1.5, 2.0):
    big = X[X.gap.abs() >= k]
    print(f"\n  Huecos ≥ {k}σ:")
    for lab, msk in (("todos", big.index == big.index), ("GEX total < 0", big.neg), ("GEX total ≥ 0", ~big.neg),
                     ("precio < gamma flip", big.below_flip == True), ("precio ≥ gamma flip", big.below_flip == False)):
        print("   ", row(big[msk], lab))
    # diferencia emparejada por día
    p = big.groupby(["day", "neg"]).cont.mean().unstack()
    dlt = (p[True] - p[False]).dropna(); a, b = dlt[dlt.index < half], dlt[dlt.index >= half]
    print(f"    diferencia GEX<0 − GEX≥0 por día: {dlt.mean():+.3f}σ (t {T.nw_t(dlt.values, 1):+.1f}; mitades {a.mean():+.3f}/{b.mean():+.3f})")
    big2 = big.copy(); print("   ", row(big2[big2.neg], "GEX<0, día siguiente", "cont_next"), "\n   ", row(big2[~big2.neg], "GEX≥0, día siguiente", "cont_next"))
X.to_pickle("/tmp/gapX.pkl")
