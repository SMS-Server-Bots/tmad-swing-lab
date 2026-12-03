"""Barrido sistemático de relaciones (03/12/2026): ¿qué variable, sola, ordena qué valores se moverán?

Variables: ~110 del Scanner (foto canónica de cierre) + ~25 nuevas de interés abierto (OI) por strike y vencimiento
(posición de las calls/puts respecto al precio, OI nuevo, concentración, plazo, OI frente a precio).
Objetivos (pensados para opciones a ~3 meses, sin umbral fijo): en 20 cierres, máximo al alza y a la baja en σ del propio
valor → DIRECCIÓN = alza − baja; MAGNITUD = el mayor de los dos. Además exceso a 5 sesiones.
Método: correlación de rango diaria (IC) en todo el universo; t con Newey-West; el periodo se parte en dos mitades y
solo cuenta lo que tiene el mismo signo y |t| ≥ 1,5 en CADA mitad (descubrir en una, confirmar en otra).
Con ~140 variables × 4 objetivos ≈ 560 pruebas, por azar saldrían ~3–5 «estables» con este filtro.
"""
import sys, sqlite3
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from swing_lab import data as D, history as H, top10 as T
from swing_lab.store import build, feature_columns

CACHE = "/home/claude/hc"
he, hi = H.load(CACHE)
eod = D.load_eod("/x", None, he); intra = D.load_intraday("/x", None, hi)
px = D.daily_prices(eod, intra)
s = build(eod)
scols = [c for c in feature_columns(s) if s[c].notna().mean() > 0.3]

# ---------- variables de OI ----------
lv = H.load_oi(CACHE)
for c in ("current_price", "strike", "call_oi", "put_oi"): lv[c] = pd.to_numeric(lv[c], errors="coerce")
lv = lv.drop_duplicates(["ticker", "day", "strike"], keep="last")
lv["rel"] = lv.strike / lv.current_price - 1
g = lv.groupby(["ticker", "day"])
f = pd.DataFrame({
    "oi_call": g.call_oi.sum(), "oi_put": g.put_oi.sum(), "price_oi": g.current_price.first(),
})
lv["c_w"] = lv.call_oi * lv.rel; lv["p_w"] = lv.put_oi * lv.rel
lv["c_otm"] = np.where(lv.rel >= 0.02, lv.call_oi, 0); lv["p_otm"] = np.where(lv.rel <= -0.02, lv.put_oi, 0)
lv["c_far"] = np.where(lv.rel >= 0.10, lv.call_oi, 0); lv["p_far"] = np.where(lv.rel <= -0.10, lv.put_oi, 0)
g = lv.groupby(["ticker", "day"])
f["call_center"] = g.c_w.sum() / f.oi_call          # dónde están las calls respecto al precio (+ = por encima)
f["put_center"] = g.p_w.sum() / f.oi_put
f["call_otm_share"] = g.c_otm.sum() / f.oi_call
f["put_otm_share"] = g.p_otm.sum() / f.oi_put
f["call_far_share"] = g.c_far.sum() / f.oi_call
f["put_far_share"] = g.p_far.sum() / f.oi_put
f["call_hhi"] = g.call_oi.apply(lambda x: ((x / x.sum()) ** 2).sum() if x.sum() > 0 else np.nan)
f["put_hhi"] = g.put_oi.apply(lambda x: ((x / x.sum()) ** 2).sum() if x.sum() > 0 else np.nan)
f = f.reset_index().sort_values(["ticker", "day"])
f["pcr_oi"] = np.log((f.oi_put + 1) / (f.oi_call + 1))
gt = f.groupby("ticker")
for k in (1, 5):
    f[f"d{k}_call_oi"] = np.log(f.oi_call + 1) - np.log(gt.oi_call.shift(k) + 1)
    f[f"d{k}_put_oi"] = np.log(f.oi_put + 1) - np.log(gt.oi_put.shift(k) + 1)
    f[f"d{k}_pcr_oi"] = f.pcr_oi - gt.pcr_oi.shift(k)
    f[f"d{k}_call_center"] = f.call_center - gt.call_center.shift(k)
    f[f"d{k}_put_center"] = f.put_center - gt.put_center.shift(k)
    f[f"ret{k}_oi"] = f.price_oi / gt.price_oi.shift(k) - 1
# OI frente a precio (idea de Raul): calls que crecen mientras el precio baja, puts que crecen mientras sube
f["calls_up_price_down5"] = f.d5_call_oi * (-np.sign(f.ret5_oi))
f["puts_up_price_up5"] = f.d5_put_oi * np.sign(f.ret5_oi)
f["net_new_oi5"] = f.d5_call_oi - f.d5_put_oi
# Plazo: parte del OI de calls/puts en vencimientos > 60 días y su cambio
ex = sqlite3.connect(f"{CACHE}/oi.sqlite")
ocols = [c for c in f.columns if c not in ("ticker", "day", "price_oi", "oi_call", "oi_put")]

# ---------- objetivos ----------
cal = sorted(px.date.unique()); pos = {d: i for i, d in enumerate(cal)}
W = px.pivot(index="date", columns="ticker", values="close").reindex(cal)
sig = np.log(W).diff().rolling(20, min_periods=10).std().shift(1)
up = pd.DataFrame(np.nan, index=W.index, columns=W.columns); dn = up.copy(); r5 = up.copy()
for i in range(len(cal) - 20):
    path = W.iloc[i:i + 21] / W.iloc[i] - 1; s20 = sig.iloc[i] * np.sqrt(20)
    up.iloc[i] = path.max() / s20; dn.iloc[i] = (-path).max() / s20
for i in range(len(cal) - 5):
    r5.iloc[i] = W.iloc[i + 5] / W.iloc[i] - 1
Y = pd.DataFrame({"dir20": (up - dn).stack(), "mag20": np.maximum(up, dn).stack(), "up20": up.stack(), "r5": r5.stack()})
Y.index.names = ["day", "ticker"]; Y = Y.reset_index()
Y["r5"] = Y.r5 - Y.groupby("day").r5.transform("mean")

X = s[T.universe(s)][["ticker", "trade_date"] + scols].rename(columns={"trade_date": "day"})
X = X.merge(f[["ticker", "day"] + ocols], on=["ticker", "day"], how="left").merge(Y, on=["ticker", "day"])
X = X.replace([np.inf, -np.inf], np.nan)
days = sorted(X.day.unique()); half = days[len(days) // 2]
print(f"panel: {len(X):,} filas, {len(days)} días ({days[0]} → {days[-1]}), {len(scols)} variables Scanner + {len(ocols)} de OI")

res = []
for col in scols + ocols:
    x = X[["day", col, "dir20", "mag20", "up20", "r5"]].dropna(subset=[col])
    if x[col].nunique() < 5: continue
    rk = x.groupby("day")[col].rank(pct=True)
    for tgt in ("dir20", "mag20", "r5"):
        y = x.groupby("day")[tgt].rank(pct=True)
        z = pd.DataFrame({"day": x.day, "a": rk, "b": y}).dropna()
        ic = z.groupby("day").apply(lambda d: d.a.corr(d.b) if len(d) > 30 else np.nan).dropna()
        if len(ic) < 20: continue
        lag = 20 if tgt != "r5" else 5
        a, b = ic[ic.index < half], ic[ic.index >= half]
        res.append(dict(var=col, origen="OI" if col in ocols else "Scanner", objetivo=tgt, ic=ic.mean(),
                        t=T.nw_t(ic.values, lag), ic1=a.mean(), t1=T.nw_t(a.values, lag) if len(a) > 5 else np.nan,
                        ic2=b.mean(), t2=T.nw_t(b.values, lag) if len(b) > 5 else np.nan, dias=len(ic)))
R = pd.DataFrame(res)
R.to_csv("research/barrido_20261203/barrido.csv", index=False)
st = R[(np.sign(R.ic1) == np.sign(R.ic2)) & (R.t1.abs() >= 1.5) & (R.t2.abs() >= 1.5)].sort_values("t", key=abs, ascending=False)
pd.set_option("display.width", 220)
print(f"\n{len(R)} pruebas; estables en las dos mitades (mismo signo, |t| ≥ 1,5 en cada una): {len(st)}")
for tgt in ("dir20", "r5", "mag20"):
    print(f"\n== {tgt} ==")
    print(st[st.objetivo == tgt][["var", "origen", "ic", "t", "ic1", "t1", "ic2", "t2"]].round(3).head(25).to_string(index=False))
