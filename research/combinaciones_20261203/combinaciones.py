"""Combinaciones de piezas (03/12/2026). Mismo panel que el barrido (Scanner + OI), objetivo para opciones:
«sube ≥ 1σ» / «baja ≥ 1σ» del propio valor en 20 cierres, y exceso a 5 sesiones.

A) Confluencias fijadas ANTES de mirar (lógica de mercado, no búsqueda):
  C1 soporte: OI de calls 5d en el quintil alto + precio 5d cayendo + tendencia CORE alcista → SUBE
  C2 cobertura en tendencia: OI de puts 5d quintil alto + precio 5d subiendo + tendencia alcista → SUBE
  C3 gamma negativa + flujo: GEX < 0 + call z ≥ 2 + tendencia alcista → SUBE   (espejo: put z ≥ 2 + bajista → BAJA)
  C4 todo alineado: tendencia + momentum tercio alto + calls z > puts z + OI calls 5d > OI puts 5d → SUBE (espejo → BAJA)
B) Modelo con interacciones (GBM, profundidad 3) entrenado solo con el pasado y 21 días de embargo.
"""
import sys, io, contextlib
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
sys.path.insert(0, ".")
src = open("research/barrido_20261203/barrido.py").read().split("res = []")[0]
with contextlib.redirect_stdout(io.StringIO()):
    exec(src)
X["dn20"] = X.up20 - X.dir20
X["UP"], X["DN"] = (X.up20 >= 1).astype(float), (X.dn20 >= 1).astype(float)
X.loc[X.up20.isna(), ["UP", "DN"]] = np.nan
q = lambda c: X.groupby("day")[c].rank(pct=True)
X["q_dc5"], X["q_dp5"], X["q_mom"] = q("d5_call_oi"), q("d5_put_oi"), q("momentum_score")
up_t, dn_t = X.trend_n > 0, X.trend_n < 0
C = {
    "C1 soporte (calls↑, precio↓, tendencia↑) → SUBE": ((X.q_dc5 >= 0.8) & (X.ret5_oi < 0) & up_t, "UP", 1),
    "C2 cobertura (puts↑, precio↑, tendencia↑) → SUBE": ((X.q_dp5 >= 0.8) & (X.ret5_oi > 0) & up_t, "UP", 1),
    "C3 GEX<0 + call z≥2 + tendencia↑ → SUBE": ((X.gex_sign < 0) & (X.otm_call_volume_z >= 2) & up_t, "UP", 1),
    "C3' GEX<0 + put z≥2 + tendencia↓ → BAJA": ((X.gex_sign < 0) & (X.otm_put_volume_z >= 2) & dn_t, "DN", -1),
    "C4 todo alineado → SUBE": (up_t & (X.q_mom >= 2 / 3) & (X.cz_minus_pz > 0) & (X.d5_call_oi > X.d5_put_oi), "UP", 1),
    "C4' todo alineado → BAJA": (dn_t & (X.q_mom <= 1 / 3) & (X.cz_minus_pz < 0) & (X.d5_call_oi < X.d5_put_oi), "DN", -1),
}
print(f"panel {len(X):,} valor-días, {X.day.nunique()} días; base: sube ≥1σ {X.UP.mean():.0%}, baja ≥1σ {X.DN.mean():.0%}")
print("\nA) Confluencias fijadas de antemano (diferencia con la base del mismo día; mitades del periodo)")
for lab, (msk, tgt, sg) in C.items():
    e = X[msk.fillna(False)].dropna(subset=[tgt])
    if len(e) < 30: print(f"  {lab}: solo {len(e)} casos"); continue
    b = X.groupby("day")[tgt].mean()
    d = e.groupby("day")[tgt].mean() - b.reindex(e.groupby("day").size().index)
    r5 = (sg * e.groupby("day").r5.mean()).dropna()
    a1, a2 = d[d.index < half], d[d.index >= half]
    print(f"  {lab:<50} n={len(e):>5} días={e.day.nunique():>3} | {tgt} {e[tgt].mean():.0%} vs base {b.reindex(e.day).mean():.0%} "
          f"(dif {d.mean()*100:+.1f} pts; mitades {a1.mean()*100:+.1f}/{a2.mean()*100:+.1f}) | exceso 5d {r5.mean()*100:+.2f}%")

print("\nB) Modelo con interacciones (walk-forward, 21 días de embargo, reentreno cada 5 días)")
feats = [c for c in scols + ocols if X[c].notna().mean() > 0.3]
days = sorted(X.day.unique()); out = []
for tgt in ("UP", "DN"):
    mdl, last = None, -99
    for i, d in enumerate(days):
        tr_days = days[:max(0, i - 21)]
        if len(tr_days) < 25: continue
        if mdl is None or i - last >= 5:
            tr = X[X.day.isin(tr_days)].dropna(subset=[tgt])
            mdl = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=200, min_samples_leaf=300,
                                                 l2_regularization=1.0, random_state=7).fit(tr[feats], tr[tgt]); last = i
        te = X[X.day == d].dropna(subset=[tgt])
        if len(te) < 50: continue
        p = mdl.predict_proba(te[feats])[:, 1]
        te = te.assign(p=p, dec=pd.qcut(pd.Series(p).rank(method="first"), 10, labels=False).values)
        out.append(pd.DataFrame({"tgt": tgt, "day": d, "p": te.p, "y": te[tgt], "dec": te.dec, "r5": te.r5}))
O = pd.concat(out)
for tgt, g in O.groupby("tgt"):
    top = g[g.dec == 9].groupby("day").y.mean(); allm = g.groupby("day").y.mean(); bot = g[g.dec == 0].groupby("day").y.mean()
    d = (top - allm).dropna(); h = sorted(d.index)[len(d) // 2]
    auc = g.groupby("day").apply(lambda x: x.p.corr(x.y, method="spearman")).mean()
    print(f"  {tgt}: {g.day.nunique()} días de prueba | decil alto {top.mean():.0%} vs todos {allm.mean():.0%} vs decil bajo {bot.mean():.0%} "
          f"| dif alto−todos {d.mean()*100:+.1f} pts (mitades {d[d.index < h].mean()*100:+.1f}/{d[d.index >= h].mean()*100:+.1f}) | corr. rango {auc:.3f}")
# ¿El modelo de SUBIDA sabe algo que no sea «este valor se mueve mucho»? Dirección neta: P(sube) − P(baja)
P = O.pivot_table(index=["day", O.groupby(["tgt", "day"]).cumcount()], columns="tgt", values="p")
