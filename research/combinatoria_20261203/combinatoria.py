"""Búsqueda sistemática de combinaciones de DOS condiciones del Scanner (+ precio/volumen), con validación honesta.
(03/12/2026, noche; reglas fijadas antes de mirar)
- ~36 condiciones binarias con umbrales simples fijados de antemano → todas las parejas (≈ 600) y cada condición sola.
- Objetivo: exceso a 5 y a 20 sesiones desde la apertura siguiente frente a valores de igual volatilidad y tamaño.
- DESCUBRIMIENTO: señales del 22/07 al 25/09/2026. CONFIRMACIÓN: 28/09 → 13/11 (5 ses.) y 28/09 → 22/10 (20 ses.).
- Se eligen las 20 mejores por |t| en descubrimiento (≥ 60 casos) y SOLO esas se miran en confirmación (≥ 30 casos).
  Cuenta como confirmada si mantiene el signo con |t| ≥ 2. Por azar se esperarían ~0–1 de 20.
"""
import sys, itertools
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
from swing_lab import history as H

he, _ = H.load("/home/claude/hc")
e = he.drop_duplicates(["ticker", "trade_date"])
def mat(col, num=True):
    x = e.pivot(index="trade_date", columns="ticker", values=col)
    if num: x = x.apply(pd.to_numeric, errors="coerce")
    return x.reindex(index=C.index, columns=C.columns)
F = {c: mat(c) for c in ("otm_call_volume_z", "otm_put_volume_z", "momentum_score", "total_gex", "iv_change",
                         "iv_z_spread", "rvol", "long_score", "put_wall_pct", "call_wall_pct", "gex_change")}
S = {c: mat(c, False) for c in ("trend", "option_signal", "unusual_flow_signal")}
intmad = F["momentum_score"].notna()
win = pd.DataFrame(np.broadcast_to(((C.index >= "2026-07-22") & (C.index <= "2026-11-13"))[:, None], C.shape),
                   index=C.index, columns=C.columns)
U = intmad & liq & win
def q(x): return x.where(U).rank(axis=1, pct=True)
r20 = np.log(C / C.shift(20))
COND = {
    "CORE ↑": S["trend"] == "↑", "CORE ↓": S["trend"] == "↓",
    "momentum 10 % alto": q(F["momentum_score"]) >= 0.9, "momentum 10 % bajo": q(F["momentum_score"]) <= 0.1,
    "CALL SURGE": F["otm_call_volume_z"] >= 2, "PUT SURGE": F["otm_put_volume_z"] >= 2,
    "CALL FADE": F["otm_call_volume_z"] <= -2, "PUT FADE": F["otm_put_volume_z"] <= -2,
    "Call Buying": S["option_signal"] == "Call Buying", "Call Selling": S["option_signal"] == "Call Selling",
    "Put Buying": S["option_signal"] == "Put Buying", "Put Selling": S["option_signal"] == "Put Selling",
    "Very High Call GEX": S["unusual_flow_signal"] == "Very High Call GEX",
    "Very High Put GEX": S["unusual_flow_signal"] == "Very High Put GEX",
    "GEX total < 0": F["total_gex"] < 0,
    "IV sube fuerte (10 %)": q(F["iv_change"]) >= 0.9, "IV cae fuerte (10 %)": q(F["iv_change"]) <= 0.1,
    "IV spread alto (10 %)": q(F["iv_z_spread"]) >= 0.9, "IV spread bajo (10 %)": q(F["iv_z_spread"]) <= 0.1,
    "RVOL ≥ 2": F["rvol"] >= 2,
    "long_score ≥ 80": F["long_score"] >= 80, "long_score ≤ 20": F["long_score"] <= 20,
    "cerca muro puts (0–2 % encima)": (F["put_wall_pct"] <= 0) & (F["put_wall_pct"] >= -2),
    "cerca muro calls (0–2 % debajo)": (F["call_wall_pct"] >= 0) & (F["call_wall_pct"] <= 2),
    "GEX cambia mucho al alza (10 %)": q(F["gex_change"]) >= 0.9, "GEX cambia mucho a la baja (10 %)": q(F["gex_change"]) <= 0.1,
    "día ≥ +1σ": dz >= 1, "día ≤ −1σ": dz <= -1,
    "cierre débil (< 30 %)": cl < 0.3, "cierre fuerte (≥ 70 %)": cl >= 0.7,
    "20d 20 % más alto": q(r20) >= 0.8, "20d 20 % más bajo": q(r20) <= 0.2,
    "volumen ≥ 2×": vr >= 2,
}
# panel largo
st = U.stack(); st = st[st]; idx = st.index
P = pd.DataFrame({"date": idx.get_level_values(0), "ticker": idx.get_level_values(1)})
for h in (5, 20):
    r, refm = fwd(h, "open")
    rr = r.stack().reindex(idx).values
    kk = key.stack().reindex(idx).values
    ref = np.array([refm.at[d, k] if (d in refm.index and np.isfinite(k) and k in refm.columns) else np.nan for d, k in zip(P.date, kk)])
    P[f"x{h}"] = rr - ref
for n, cnd in COND.items():
    P[n] = cnd.reindex(index=C.index, columns=C.columns).stack().reindex(idx).fillna(False).astype(bool).values
names = list(COND)
DISC = P.date <= "2026-09-25"
CONF = {5: (P.date >= "2026-09-28") & (P.date <= "2026-11-13"), 20: (P.date >= "2026-09-28") & (P.date <= "2026-10-22")}
print(f"panel {len(P):,} valor-días TMAD; {len(names)} condiciones; descubrimiento {DISC.sum():,} filas")

def tstat(sub, h):
    y = sub.dropna(subset=[f"x{h}"])
    if len(y) == 0: return np.nan, np.nan, 0
    w = y.assign(wk=pd.to_datetime(y.date).dt.to_period("W")).groupby("wk")[f"x{h}"].mean()
    return y[f"x{h}"].mean(), T.nw_t(w.values, 1 if h == 5 else 4), len(y)

combos = [(a,) for a in names] + list(itertools.combinations(names, 2))
for h in (5, 20):
    res = []
    for cb in combos:
        m = np.logical_and.reduce([P[c].values for c in cb])
        sd = P[m & DISC.values]
        if sd[f"x{h}"].notna().sum() < 60: continue
        mu, t, n = tstat(sd, h)
        res.append((cb, mu, t, n, m))
    R = sorted(res, key=lambda z: -abs(z[2]) if np.isfinite(z[2]) else 0)
    print(f"\n=== {h} sesiones: {len(res)} combinaciones con ≥ 60 casos en descubrimiento; las 20 mejores y su confirmación ===")
    ok = 0
    for cb, mu, t, n, m in R[:20]:
        sc = P[m & CONF[h].values]
        mu2, t2, n2 = tstat(sc, h)
        conf = n2 >= 30 and np.isfinite(t2) and np.sign(t2) == np.sign(t) and abs(t2) >= 2
        ok += conf
        print(f"  {' + '.join(cb):<62} desc {mu*100:+.2f}% (t {t:+.1f}, n {n}) | conf {mu2*100:+.2f}% (t {t2:+.1f}, n {n2}){'  ✔' if conf else ''}")
    print(f"  Confirmadas: {ok} de 20")
