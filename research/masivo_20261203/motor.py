"""Motor de eventos sobre 2 años de Massive (todo EE. UU., 11/2024–11/2026), mismo método que deriva_20261203:
referencia = media de los valores líquidos del mismo decil de volatilidad (σ 60 días) y tercio de tamaño ($ 20 días),
misma ventana. t semanal con Newey-West. Año 1 = hasta 24/11/2025, año 2 = después."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from swing_lab import top10 as T

m = pd.read_pickle("/home/claude/data/massive/all.pkl"); m = m[m.ticker.str.fullmatch(r"[A-Z]{1,5}")]
P = {k: m.pivot(index="date", columns="ticker", values=k).sort_index().astype("float64") for k in ("o", "h", "l", "c", "v")}
O, Hh, L, C, V = P["o"], P["h"], P["l"], P["c"], P["v"]
lr = np.log(C).diff()
sig = lr.rolling(60, min_periods=60).std().shift(1)
dv = (C * V).rolling(20, min_periods=20).mean().shift(1)
vr = V / V.rolling(20, min_periods=20).mean().shift(1)
liq = (C.shift(1) >= 5) & (dv >= 10e6) & sig.notna()
cl = ((C - L) / (Hh - L)).where(Hh > L, 0.5)
dz = lr / sig
key = sig.where(liq).rank(axis=1, pct=True).mul(10).clip(upper=9.999).apply(np.floor) * 3 + \
    dv.where(liq).rank(axis=1, pct=True).mul(3).clip(upper=2.999).apply(np.floor)
dates = list(C.index)
HS = (5, 20, 40, 60)
_cache = {}


def fwd(h, entry):
    """Retorno de la entrada (cierre de d u apertura de d+1) a h sesiones, indexado por el día de señal d."""
    k = (h, entry)
    if k not in _cache:
        if entry == "close":
            r = C.shift(-h) / C - 1
        else:
            r = C.shift(-h) / O.shift(-1) - 1      # apertura de d+1 → cierre de d+h
        r = r.clip(-0.8, 3)
        lg = pd.DataFrame({"f": r.where(liq).stack(), "k": key.stack()}).dropna()
        ref = lg.groupby([lg.index.get_level_values(0), "k"]).f.mean()
        refm = ref.unstack()
        _cache[k] = (r, refm)
    return _cache[k]


def study(lab, cond, sign=1, entry="open", show=True):
    st = cond.fillna(False).stack(); st = st[st]
    idx = st.index
    rows = pd.DataFrame({"date": idx.get_level_values(0), "ticker": idx.get_level_values(1)})
    rows["k"] = [key.at[d, t] for d, t in idx]
    out = [f"{lab:<58} n={len(rows):>5}"]
    res = {}
    for h in HS:
        r, refm = fwd(h, entry)
        rr = np.array([r.at[d, t] for d, t in idx])
        rf = np.array([refm.at[d, k] if (d in refm.index and np.isfinite(k) and k in refm.columns) else np.nan
                       for d, k in zip(rows.date, rows.k)])
        x = sign * (rr - rf)
        rows[f"x{h}"] = x
        y = rows.dropna(subset=[f"x{h}"])
        if len(y) < 30:
            out.append(f"{h}d —"); continue
        w = y.assign(wk=pd.to_datetime(y.date).dt.to_period("W")).groupby("wk")[f"x{h}"].mean()
        a, b = y[y.date < "2025-11-25"][f"x{h}"].mean(), y[y.date >= "2025-11-25"][f"x{h}"].mean()
        t = T.nw_t(w.values, max(1, h // 5))
        res[h] = (y[f"x{h}"].mean(), t, a, b, y[f"x{h}"].median())
        out.append(f"{h}d {y[f'x{h}'].mean()*100:+.2f}% (t {t:+.1f}; {a*100:+.1f}/{b*100:+.1f}; med {y[f'x{h}'].median()*100:+.2f})")
    if show:
        print("  ".join(out))
    return rows, res
