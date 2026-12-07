"""Mapa exhaustivo de precio y volumen (combinaciones de 3 de 5 dimensiones) DENTRO del universo con opciones.
Mismo protocolo que mapa_2y_20261203: descubrir en el año 1 (|t| ≥ 3, ≥ 100 casos) y confirmar en el año 2 (mismo signo,
|t| ≥ 2, ≥ 100). Horizontes 5, 20 y 60 sesiones."""
import sys, io, contextlib, itertools
sys.path.insert(0, "research/universo_opciones_20261207")
import motor_u  # noqa: F401  (parchea el motor antes de ejecutar el mapa)
src = open("research/mapa_2y_20261203/mapa.py").read().split("out = []")[0].replace("for h in (5, 20):\n    r, refm", "for h in (5, 20, 60):\n    r, refm")
with contextlib.redirect_stdout(io.StringIO()):
    exec(src)
print("valor-días en el mapa:", len(L))
NAMES = {"r": RN, "v": VN, "w": WN, "g": GN, "t": TN}
rows = []
hs = [(h, lag) for h, lag in ((5, 1), (20, 4), (60, 12)) if f"x{h}" in L.columns]
for dims in itertools.combinations(["r", "v", "w", "g", "t"], 3):
    for h, lag in hs:
        col = f"x{h}"
        W = L.dropna(subset=[col]).groupby(list(dims) + ["year", "wk"])[col].agg(["mean", "size"]).reset_index()
        for k, g in W.groupby(list(dims)):
            res = {}
            for y in (1, 2):
                gy = g[g.year == y]; n = int(gy["size"].sum())
                res[y] = (float((gy["mean"] * gy["size"]).sum() / n) if n else np.nan, T.nw_t(gy["mean"].values, lag) if len(gy) > 8 else np.nan, n)
            rows.append(dict(h=h, celda=" · ".join(NAMES[d][i] for d, i in zip(dims, k)), dims="".join(dims),
                             m1=res[1][0], t1=res[1][1], n1=res[1][2], m2=res[2][0], t2=res[2][1], n2=res[2][2]))
R = pd.DataFrame(rows); R.to_csv("research/universo_opciones_20261207/mapa_u.csv", index=False)
for h, _ in hs:
    A = R[(R.h == h) & (R.n1 >= 100)]
    D = A[A.t1.abs() >= 3]
    C2 = D[(D.n2 >= 100) & (np.sign(D.t2) == np.sign(D.t1)) & (D.t2.abs() >= 2)].copy()
    C2["prom"] = (C2.m1 + C2.m2) / 2
    print(f"\n=== {h} sesiones: {len(A)} celdas; descubiertas {len(D)}; CONFIRMADAS {len(C2)} ===")
    for r in C2.sort_values("prom").itertuples():
        print(f"  {r.celda:<60} año 1 {r.m1*100:+.2f}% (t {r.t1:+.1f}, n {r.n1}) | año 2 {r.m2*100:+.2f}% (t {r.t2:+.1f}, n {r.n2})")
