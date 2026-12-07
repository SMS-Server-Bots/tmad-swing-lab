"""«Momentos de mercado» con 2 años de Massive, dentro del universo con opciones (08/12/2026).
Régimen del día (sabido ese día): SPY sobre/bajo su media de 50 sesiones × volatilidad de 20 días del SPY sobre/bajo su mediana
de 250 sesiones → 4 regímenes. En cada uno, mapa de 2 dimensiones (movimiento del día, volumen, VWAP, hueco, tendencia 20 d).
Descubrir en el año 1 (|t| ≥ 3, ≥ 100 casos) y confirmar en el año 2 dentro del MISMO régimen (mismo signo, |t| ≥ 2, ≥ 100)."""
import sys, io, contextlib, itertools
sys.path.insert(0, "research/universo_opciones_20261207")
import motor_u  # noqa: F401
src = open("research/mapa_2y_20261203/mapa.py").read().split("out = []")[0].replace("for h in (5, 20):\n    r, refm", "for h in (5, 20, 60):\n    r, refm")
with contextlib.redirect_stdout(io.StringIO()):
    exec(src)
import motor as M
spy = M.m[M.m.ticker == "SPY"].set_index("date").c.sort_index()
lrs = np.log(spy).diff(); vol = lrs.rolling(20).std()
tend = np.where(spy > spy.rolling(50).mean(), "SPY↑", "SPY↓")
vreg = np.where(vol > vol.rolling(250, min_periods=120).median(), "vol alta", "vol baja")
REG = pd.Series([f"{a} {b}" for a, b in zip(tend, vreg)], index=spy.index)
REG[vol.rolling(250, min_periods=120).median().isna() | spy.rolling(50).mean().isna()] = np.nan
L["reg"] = L.date.map(REG)
print("días por régimen y año:")
print(pd.crosstab(pd.Series(REG.dropna().index).map(lambda d: 1 if d < "2025-11-25" else 2).values, REG.dropna().values).to_string())
NAMES = {"r": RN, "v": VN, "w": WN, "g": GN, "t": TN}
rows = []
for reg in sorted(L.reg.dropna().unique()):
    Lr = L[L.reg == reg]
    for dims in itertools.combinations(["r", "v", "w", "g", "t"], 2):
        for h, lag in ((5, 1), (20, 4), (60, 12)):
            col = f"x{h}"
            W = Lr.dropna(subset=[col]).groupby(list(dims) + ["year", "wk"])[col].agg(["mean", "size"]).reset_index()
            for k, gg in W.groupby(list(dims)):
                res = {}
                for y in (1, 2):
                    gy = gg[gg.year == y]; n = int(gy["size"].sum())
                    res[y] = (float((gy["mean"] * gy["size"]).sum() / n) if n else np.nan, T.nw_t(gy["mean"].values, lag) if len(gy) > 6 else np.nan, n)
                rows.append(dict(reg=reg, h=h, celda=" · ".join(NAMES[d][i] for d, i in zip(dims, k)),
                                 m1=res[1][0], t1=res[1][1], n1=res[1][2], m2=res[2][0], t2=res[2][1], n2=res[2][2]))
R = pd.DataFrame(rows); R.to_csv("research/estados_gex_20261208/regimenes.csv", index=False)
for h in (5, 20, 60):
    A = R[(R.h == h) & (R.n1 >= 100)]; D = A[A.t1.abs() >= 3]
    C2 = D[(D.n2 >= 100) & (np.sign(D.t2) == np.sign(D.t1)) & (D.t2.abs() >= 2)]
    print(f"\n=== {h} sesiones: {len(A)} celdas-régimen; descubiertas {len(D)}; CONFIRMADAS {len(C2)} ===")
    for r in C2.sort_values("m1").itertuples():
        print(f"  [{r.reg}] {r.celda:<36} año 1 {r.m1*100:+.2f}% (t {r.t1:+.1f}, n {r.n1}) | año 2 {r.m2*100:+.2f}% (t {r.t2:+.1f}, n {r.n2})")
