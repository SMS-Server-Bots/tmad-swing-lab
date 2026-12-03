"""MAPA EXHAUSTIVO de precio y volumen (2 años de Massive, todo EE. UU.), para no elegir ideas a mano (03/12/2026, noche).
Cada valor-día líquido se clasifica en una celda de 5 dimensiones fijadas de antemano:
  movimiento del día en σ (≤ −3 | −3…−1 | −1…+1 | +1…+3 | ≥ +3) × volumen relativo (< 0,8 | 0,8–2 | 2–3 | ≥ 3)
  × cierre frente al VWAP del día (bajo | sobre) × hueco de apertura en σ (≤ −1 | sin hueco | ≥ +1)
  × tendencia de 20 días (20 % más hundido | medio | 20 % más fuerte)  = 360 celdas.
Exceso a 5 y 20 sesiones desde la apertura siguiente frente a valores de igual volatilidad y tamaño.
Protocolo: DESCUBRIR en el año 1 (dic 2024 – nov 2025: |t| ≥ 3 y ≥ 100 casos) y CONFIRMAR en el año 2 (mismo signo, |t| ≥ 2,
≥ 100 casos). Con 720 pruebas, por azar pasarían el filtro del año 1 unas 2 y confirmarían ~0."""
import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
VW = m.pivot(index="date", columns="ticker", values="vw").sort_index().reindex(index=C.index, columns=C.columns)
gapz = np.log(O / C.shift(1)) / sig
q20 = np.log(C / C.shift(20)).where(liq).rank(axis=1, pct=True)
X = {}
for h in (5, 20):
    r, refm = fwd(h, "open")
    xs = pd.DataFrame(np.nan, index=C.index, columns=C.columns)
    for d in C.index:
        if d not in refm.index: continue
        xs.loc[d] = r.loc[d].values - refm.loc[d].reindex(key.loc[d].values).values
    X[h] = xs
def code(df, bins):
    return pd.DataFrame(np.digitize(df.values, bins), index=df.index, columns=df.columns)
cr = code(dz, [-3, -1, 1, 3]); cv = code(vr, [0.8, 2, 3]); cw = (C >= VW).astype(int); cg = code(gapz, [-1, 1])
ct = code(q20, [0.2, 0.8])
ok = liq & dz.notna() & vr.notna() & VW.notna() & gapz.notna() & q20.notna()
st = ok.stack(); st = st[st]; idx = st.index
L = pd.DataFrame({"date": idx.get_level_values(0)})
for nm, df in (("r", cr), ("v", cv), ("w", cw), ("g", cg), ("t", ct)):
    L[nm] = df.stack().reindex(idx).values.astype(int)
for h in X:
    L[f"x{h}"] = X[h].stack().reindex(idx).values
L["year"] = np.where(L.date < "2025-11-25", 1, 2)
L["wk"] = pd.to_datetime(L.date).dt.to_period("W").astype(str)
print(f"valor-días líquidos: {len(L):,}")
RN = ["≤−3σ", "−3…−1σ", "plano", "+1…+3σ", "≥+3σ"]; VN = ["vol<0,8×", "vol 0,8–2×", "vol 2–3×", "vol≥3×"]
WN = ["bajo VWAP", "sobre VWAP"]; GN = ["hueco↓", "sin hueco", "hueco↑"]; TN = ["hundido", "medio", "fuerte"]
out = []
for h, lag in ((5, 1), (20, 4)):
    col = f"x{h}"
    W = L.dropna(subset=[col]).groupby(["r", "v", "w", "g", "t", "year", "wk"])[col].agg(["mean", "size"]).reset_index()
    for key_, g in W.groupby(["r", "v", "w", "g", "t"]):
        res = {}
        for y in (1, 2):
            gy = g[g.year == y]
            n = int(gy["size"].sum())
            mu = float((gy["mean"] * gy["size"]).sum() / n) if n else np.nan
            t = T.nw_t(gy["mean"].values, lag) if len(gy) > 8 else np.nan
            res[y] = (mu, t, n)
        out.append(dict(h=h, r=RN[key_[0]], v=VN[key_[1]], w=WN[key_[2]], g=GN[key_[3]], t=TN[key_[4]],
                        m1=res[1][0], t1=res[1][1], n1=res[1][2], m2=res[2][0], t2=res[2][1], n2=res[2][2]))
R = pd.DataFrame(out)
R.to_csv("research/mapa_2y_20261203/mapa_celdas.csv", index=False)
for h in (5, 20):
    D = R[(R.h == h) & (R.n1 >= 100) & (R.t1.abs() >= 3)]
    C2 = D[(D.n2 >= 100) & (np.sign(D.t2) == np.sign(D.t1)) & (D.t2.abs() >= 2)]
    print(f"\n=== {h} sesiones: {len(R[(R.h == h) & (R.n1 >= 100)])} celdas con ≥ 100 casos; descubiertas en el año 1: {len(D)}; CONFIRMADAS en el año 2: {len(C2)} ===")
    for r in C2.sort_values("t1").itertuples():
        print(f"  {r.r:<8} {r.v:<11} {r.w:<11} {r.g:<10} {r.t:<8} | año 1 {r.m1*100:+.2f}% (t {r.t1:+.1f}, n {r.n1}) | año 2 {r.m2*100:+.2f}% (t {r.t2:+.1f}, n {r.n2})")
    nc = D[~D.index.isin(C2.index)]
    print(f"  descubiertas que NO confirman: {len(nc)}")
