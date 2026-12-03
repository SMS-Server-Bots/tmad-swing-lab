"""¿Sirven los módulos del bot CONECTADOS entre sí? (03/12/2026, fijado antes de mirar)
A) Fusión simple: media de las puntuaciones de todos los módulos, normalizadas por día y con el signo de la lectura del bot.
B) Modelo que aprende las combinaciones y su dependencia del régimen (GBM con todas las puntuaciones de módulo + las de
   mercado: contexto, amplitud, estrés VIX, crédito), entrenado SOLO con días anteriores (embargo de 6 días a 5 sesiones y
   de 21 a 20 sesiones), reentrenado cada 5 días. Se evalúa fuera de muestra: correlación de rango diaria y quintil alto − bajo.
C) Por régimen: cada módulo en días de contexto de mercado alcista (> +10) frente a bajista (< −10), en cada mitad.
Exceso frente a valores de igual volatilidad y tamaño, entrada en la apertura siguiente (Massive)."""
import sys, io, contextlib
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
src = open("research/modulos_bot_20261203/modulos.py").read().split("DISC, CONF =")[0]
with contextlib.redirect_stdout(io.StringIO()):
    exec(src)
MK = ["market_context_score", "market_breadth_score", "vix_stress_score", "credit_risk_on_score"]
for c in MK: o[c] = pd.to_numeric(o[c], errors="coerce")
mods = [c for c in SC if o[c].notna().mean() > 0.3]
days = sorted(o.snapshot_date.unique())
half = "2026-09-25"
def daily_ic(df, col, tgt):
    v = df.dropna(subset=[col, tgt]).groupby("snapshot_date").apply(
        lambda g: g[col].rank().corr(g[tgt].rank()) if len(g) >= 50 else np.nan)
    return pd.to_numeric(v, errors="coerce").dropna()
def report(lab, df, col, h):
    v = daily_ic(df, col, f"x{h}")
    s = df.dropna(subset=[col, f"x{h}"]).copy()
    s["q"] = s.groupby("snapshot_date")[col].transform(lambda x: pd.qcut(x.rank(method="first"), 5, labels=False))
    sp = s[s.q == 4].groupby("snapshot_date")[f"x{h}"].mean() - s[s.q == 0].groupby("snapshot_date")[f"x{h}"].mean()
    a, b = v[v.index <= half], v[v.index > half]
    print(f"  {lab:<44} {h:>2}d: IC {v.mean():+.3f} (t {T.nw_t(v.values, 1 if h == 5 else 4):+.1f}; 1ª {a.mean():+.3f} / 2ª {b.mean():+.3f}) "
          f"| quintil alto − bajo {sp.mean()*100:+.2f}% (1ª {sp[sp.index <= half].mean()*100:+.2f} / 2ª {sp[sp.index > half].mean()*100:+.2f}) | días {len(v)}")
print("A) Fusión simple de todos los módulos con el signo del bot")
Z = o.groupby("snapshot_date")[mods].transform(lambda x: (x - x.mean()) / (x.std() + 1e-9))
o["fusion"] = sum(SC[c] * Z[c].fillna(0) for c in mods) / len(mods)
for h in (5, 20): report("fusión simple", o, "fusion", h)
print("\nB) Modelo con combinaciones y régimen (fuera de muestra)")
feats = mods + MK
for h, emb in ((5, 6), (20, 21)):
    preds, mdl, last = [], None, -99
    for i, d in enumerate(days):
        tr_days = days[:max(0, i - emb)]
        if len(tr_days) < 25: continue
        if mdl is None or i - last >= 5:
            tr = o[o.snapshot_date.isin(tr_days)].dropna(subset=[f"x{h}"])
            if len(tr) < 5000: continue
            mdl = HistGradientBoostingRegressor(max_depth=3, learning_rate=0.05, max_iter=200, min_samples_leaf=400,
                                                l2_regularization=1.0, random_state=7).fit(tr[feats], tr[f"x{h}"].clip(-0.5, 0.5)); last = i
        te = o[o.snapshot_date == d]
        if mdl is None or te.empty: continue
        preds.append(pd.Series(mdl.predict(te[feats]), index=te.index))
    o[f"pred{h}"] = pd.concat(preds) if preds else np.nan
    report(f"modelo combinado (objetivo {h} sesiones)", o[o[f"pred{h}"].notna()], f"pred{h}", h)
    oo = o[o[f"pred{h}"].notna()]
    print("     por mes:", {m: round(v, 3) for m, v in daily_ic(oo, f"pred{h}", f"x{h}").groupby(lambda x: x[:7]).mean().items()})
print("\nC) Cada módulo según el contexto de mercado del día (IC a 5 sesiones; 1ª mitad / 2ª mitad)")
on, off = o.market_context_score > 10, o.market_context_score < -10
print(f"  días alcistas: {o[on].snapshot_date.nunique()} (1ª {o[on & (o.snapshot_date <= half)].snapshot_date.nunique()}, 2ª {o[on & (o.snapshot_date > half)].snapshot_date.nunique()}); "
      f"bajistas: {o[off].snapshot_date.nunique()} (1ª {o[off & (o.snapshot_date <= half)].snapshot_date.nunique()}, 2ª {o[off & (o.snapshot_date > half)].snapshot_date.nunique()})")
for c in mods:
    out = [f"  {c:<34}"]
    for lab, m in (("alcista", on), ("bajista", off)):
        v = daily_ic(o[m], c, "x5") * SC[c]
        a, b = v[v.index <= half], v[v.index > half]
        out.append(f"{lab} {a.mean():+.3f}/{b.mean():+.3f}")
    print("  ".join(out))
