"""Robustez de los dos efectos de deriva.py: por año, por tamaño (volumen en dólares), mediana y sin los extremos."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from swing_lab import top10 as T
E = pd.read_pickle("/tmp/deriva_E.pkl")
m = pd.read_pickle("/home/claude/data/massive/all.pkl")
m = m.sort_values(["ticker", "date"]).reset_index(drop=True)
m["dv"] = m.c * m.v
m["dv20"] = m.groupby("ticker").dv.transform(lambda x: x.rolling(20, min_periods=20).mean().shift(1))
E = E.merge(m[["date", "ticker", "dv20", "c"]], on=["date", "ticker"], how="left")
E["tam"] = pd.cut(E.dv20, [0, 30e6, 150e6, np.inf], labels=["10–30 M$/día", "30–150 M$/día", ">150 M$/día"])
def wk(e, col, lag):
    w = e.dropna(subset=[col]).assign(wk=lambda x: pd.to_datetime(x.date).dt.to_period("W")).groupby("wk")[col].mean()
    return f"{w.mean()*100:+.2f}% (t {T.nw_t(w.values, lag):+.1f}; mediana {e[col].median()*100:+.2f}%)"
for lab, e in (("SUBIDA con cierre débil → luego cae", E[(E.side == "SUBE") & ~E.strong]),
               ("SUBIDA, todas", E[E.side == "SUBE"]),
               ("BAJADA con cierre en mínimos → sigue cayendo", E[(E.side == "BAJA") & E.strong])):
    print(f"\n== {lab} (exceso a favor del movimiento inicial; negativo = se da la vuelta) ==")
    for g, x in [("todas", e)] + [(str(y), x) for y, x in e.groupby("year")] + [(str(k), x) for k, x in e.groupby("tam", observed=True)]:
        x2 = x[x.x20.abs() < x.x20.abs().quantile(0.98)] if len(x) > 50 else x
        print(f"  {g:<16} n={len(x):>4} | 5d {wk(x, 'x5', 1)} | 20d {wk(x, 'x20', 4)} | 20d sin 2 % extremos {wk(x2, 'x20', 4)}")
