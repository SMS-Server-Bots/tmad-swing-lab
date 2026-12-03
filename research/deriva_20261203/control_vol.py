"""Control: ¿es solo que los valores muy volátiles van peor (efecto lotería, ya visto en SHORT_HIGHVOL)?
Referencia = media de los valores líquidos del MISMO decil de volatilidad (σ 60 días) y del mismo tercio de
volumen en dólares, el mismo día y la misma ventana. Además: subida de 3σ SIN volumen (≤ 1,5×) como placebo."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from swing_lab import top10 as T
m = pd.read_pickle("/home/claude/data/massive/all.pkl"); m = m[m.ticker.str.fullmatch(r"[A-Z]{1,5}")]
P = {k: m.pivot(index="date", columns="ticker", values=k).sort_index() for k in ("o", "h", "l", "c", "v")}
C, Hh, L, V = P["c"], P["h"], P["l"], P["v"]
lr = np.log(C).diff(); sig = lr.rolling(60, min_periods=60).std().shift(1)
dv = (C * V).rolling(20, min_periods=20).mean().shift(1); vr = V / V.rolling(20, min_periods=20).mean().shift(1)
liq = (C.shift(1) >= 5) & (dv >= 10e6) & sig.notna(); dz = lr / sig
cl = ((C - L) / (Hh - L)).where(Hh > L, 0.5)
f20 = (C.shift(-20) / C - 1).clip(-0.8, 3)
sd = sig.where(liq).rank(axis=1, pct=True).mul(10).clip(upper=9.999).apply(np.floor)
dd = dv.where(liq).rank(axis=1, pct=True).mul(3).clip(upper=2.999).apply(np.floor)
key = sd * 3 + dd
long = pd.DataFrame({"f": f20.where(liq).stack(), "k": key.stack()}).dropna()
ref = long.groupby([long.index.get_level_values(0), "k"]).f.mean()
def run(lab, cond):
    st = cond.stack(); st = st[st]
    x = []
    for d, t in st.index:
        k = key.at[d, t]; r = f20.at[d, t]
        if np.isfinite(r) and np.isfinite(k) and (d, k) in ref.index:
            x.append((d, r - ref.loc[(d, k)], r - f20.loc[d][liq.loc[d]].mean()))
    X = pd.DataFrame(x, columns=["date", "x_vol", "x_all"]); X["y"] = np.where(X.date < "2025-11-25", 1, 2)
    w = X.assign(wk=pd.to_datetime(X.date).dt.to_period("W")).groupby("wk")[["x_vol", "x_all"]].mean()
    print(f"{lab:<44} n={len(X):>4} | frente a todos {X.x_all.mean()*100:+.2f}% | frente a valores de igual volatilidad y tamaño "
          f"{X.x_vol.mean()*100:+.2f}% (t {T.nw_t(w.x_vol.values, 4):+.1f}; año 1 {X[X.y==1].x_vol.mean()*100:+.2f}%, año 2 {X[X.y==2].x_vol.mean()*100:+.2f}%; mediana {X.x_vol.median()*100:+.2f}%)")
up = (dz >= 3) & liq
run("Subida ≥3σ, vol ≥3×, cierre débil", up & (vr >= 3) & (cl < 0.7))
run("Subida ≥3σ, vol ≥3×, cierre fuerte", up & (vr >= 3) & (cl >= 0.7))
run("Subida ≥3σ, vol ≥3×, todas", up & (vr >= 3))
run("Placebo: subida ≥3σ SIN volumen (≤1,5×)", up & (vr <= 1.5))
run("Bajada ≤−3σ, vol ≥3×, cierre en mínimos (−)", (dz <= -3) & liq & (vr >= 3) & (cl <= 0.3))
