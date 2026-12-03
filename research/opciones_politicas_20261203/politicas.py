"""Matriz de políticas de opciones (propuesta de la revisión de ChatGPT), definida ANTES de mirar resultados:
vencimiento 30/60/90 días × delta 0,30/0,50/0,70 × salida a 5/10/20 sesiones, y spread comprado (0,50 − 0,25 de delta).
Sin primas históricas: Black-Scholes con IV = volatilidad realizada de 60 días × 1,0 (optimista) y × 1,3 (más realista tras
un evento). Se mantiene la IV hasta la salida (no se modela la caída de IV ni el diferencial compra/venta).
Entrada en la apertura siguiente. Resultado en % de la prima pagada (media, mediana y % de operaciones ganadoras)."""
import sys, io, contextlib, math
import numpy as np, pandas as pd
from scipy.stats import norm
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
src = open("research/trayectoria_20261203/trayectoria.py").read().split('HS = (1, 2')[0]
with contextlib.redirect_stdout(io.StringIO()):
    exec(src)
# REBOTE_CALLS (Scanner, 22/07–20/11/2026)
from swing_lab import history as H
he, _ = H.load("/home/claude/hc"); e = he.drop_duplicates(["ticker", "trade_date"])
mom = e.pivot(index="trade_date", columns="ticker", values="momentum_score").apply(pd.to_numeric, errors="coerce").reindex(index=C.index, columns=C.columns)
cz = e.pivot(index="trade_date", columns="ticker", values="otm_call_volume_z").apply(pd.to_numeric, errors="coerce").reindex(index=C.index, columns=C.columns)
STRATS["REBOTE_CALLS"] = ((mom.rank(axis=1, pct=True) <= 0.1) & (cz >= 2) & liq, 1)
dates = list(C.index); di = {d: i for i, d in enumerate(dates)}
def price(S, K, T, s, call):
    if T <= 1e-9: return max(S - K, 0.0) if call else max(K - S, 0.0)
    v = s * math.sqrt(T); d1 = (math.log(S / K) + 0.5 * v * v) / v; d2 = d1 - v
    c = S * norm.cdf(d1) - K * norm.cdf(d2)
    return c if call else c - S + K
def strike(S, T, s, delta, call):
    v = s * math.sqrt(T); d1 = norm.ppf(delta) if call else norm.ppf(1 - delta)
    return S * math.exp(-d1 * v + 0.5 * v * v)
rows = []
for name, (cond, sg) in STRATS.items():
    call = sg > 0
    st = cond.fillna(False).stack(); st = st[st]
    ev = []
    for d, t in st.index:
        i = di[d]
        if i + 21 >= len(dates): continue
        S0 = O[t].iloc[i + 1]; rv = sig.at[d, t] * math.sqrt(252)
        if not (np.isfinite(S0) and np.isfinite(rv)) or rv <= 0: continue
        path = {h: C[t].iloc[i + h] for h in (5, 10, 20)}
        if not all(np.isfinite(v) for v in path.values()): continue
        ev.append((S0, rv, path))
    for mult in (1.0, 1.3):
        for dte in (30, 60, 90):
            T0 = dte / 252
            for struct, deltas in (("0,30", (0.30,)), ("0,50", (0.50,)), ("0,70", (0.70,)), ("spread 0,50−0,25", (0.50, 0.25))):
                res = {5: [], 10: [], 20: []}
                for S0, rv, path in ev:
                    s = rv * mult
                    Ks = [strike(S0, T0, s, dl, call) for dl in deltas]
                    p0 = price(S0, Ks[0], T0, s, call) - (price(S0, Ks[1], T0, s, call) if len(Ks) > 1 else 0)
                    if p0 <= 0: continue
                    for h in res:
                        T1 = max(T0 - h / 252, 0)
                        p1 = price(path[h], Ks[0], T1, s, call) - (price(path[h], Ks[1], T1, s, call) if len(Ks) > 1 else 0)
                        res[h].append(p1 / p0 - 1)
                for h, v in res.items():
                    v = np.array(v)
                    rows.append(dict(estrategia=name, iv=f"RV×{mult}", dte=dte, estructura=struct, salida=h, n=len(v),
                                     media=v.mean() * 100, mediana=np.median(v) * 100, gana=(v > 0).mean() * 100))
R = pd.DataFrame(rows); R.to_csv("research/opciones_politicas_20261203/matriz.csv", index=False)
pd.set_option("display.width", 220)
for name in STRATS:
    x = R[R.estrategia == name]
    print(f"\n=== {name} ({'calls' if STRATS[name][1] > 0 else 'puts'}; n {int(x.n.max())}) — media % de la prima | (mediana) | % ganadoras ===")
    for iv in ("RV×1.0", "RV×1.3"):
        y = x[x.iv == iv]
        piv = y.assign(c=y.apply(lambda r: f"{r.media:+.0f} ({r.mediana:+.0f}) {r.gana:.0f}%", axis=1)).pivot_table(
            index=["dte", "estructura"], columns="salida", values="c", aggfunc="first")
        piv.columns = [f"salida {c} ses." for c in piv.columns]
        print(f"-- IV = {iv}"); print(piv.to_string())
