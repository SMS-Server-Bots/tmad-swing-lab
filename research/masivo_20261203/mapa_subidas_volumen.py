"""Estructura del efecto «día de subida con volumen → peor después» (descriptivo, para entender, no para elegir umbrales):
subidas ≥ 1σ con volumen ≥ 2×, por quintil del retorno previo de 20 días y por dónde cierra en el rango del día.
Exceso a 20 sesiones frente a igual volatilidad y tamaño, entrada en la apertura siguiente; año 1 / año 2.
Además: ¿qué pasó con los hundidos en la ventana del Scanner (22/07–22/10/2026)? (para contrastar REBOTE_CALLS_V1)."""
import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
r20 = np.log(C / C.shift(20)); q20 = r20.where(liq).rank(axis=1, pct=True)
base = (dz >= 1) & (vr >= 2) & liq
r, refm = fwd(20, "open")
st = base.fillna(False).stack(); st = st[st]; idx = st.index
D = pd.DataFrame({"date": idx.get_level_values(0), "ticker": idx.get_level_values(1)})
D["q"] = [q20.at[d, t] for d, t in idx]; D["cl"] = [cl.at[d, t] for d, t in idx]; D["k"] = [key.at[d, t] for d, t in idx]
D["x"] = [r.at[d, t] for d, t in idx]
D["x"] = D.x - np.array([refm.at[d, k] if (d in refm.index and np.isfinite(k) and k in refm.columns) else np.nan for d, k in zip(D.date, D.k)])
D["qq"] = pd.cut(D.q, [0, .2, .4, .6, .8, 1], labels=["Q1 hundidos", "Q2", "Q3", "Q4", "Q5 fuertes"])
D["cierre"] = np.where(D.cl >= 0.7, "fuerte", "débil")
D["año"] = np.where(D.date < "2025-11-25", "a1", "a2")
t = D.dropna(subset=["x"]).groupby(["qq", "cierre"], observed=True).agg(n=("x", "size"), media=("x", "mean"), mediana=("x", "median"))
t["año1"] = D[D.año == "a1"].groupby(["qq", "cierre"], observed=True).x.mean()
t["año2"] = D[D.año == "a2"].groupby(["qq", "cierre"], observed=True).x.mean()
print("Subidas ≥ 1σ con volumen ≥ 2× (n total %d): exceso a 20 sesiones" % D.x.notna().sum())
print((t[["media", "mediana", "año1", "año2"]] * 100).round(2).join(t.n).to_string())
print("\nVentana del Scanner, los hundidos (20d en el 10 % más bajo), exceso a 20 sesiones desde la apertura siguiente:")
for a, b in (("2025-11-25", "2026-07-21"), ("2026-07-22", "2026-10-22")):
    rows, res = study(f"  hundidos {a} → {b}", (q20 <= 0.1) & liq & pd.DataFrame(
        np.broadcast_to(((C.index >= a) & (C.index <= b))[:, None], C.shape), index=C.index, columns=C.columns), 1, "open", show=False)
    y = rows.dropna(subset=["x20"]); print(f"  hundidos {a} → {b}: n {len(y)}, 20d {y.x20.mean()*100:+.2f}% (mediana {y.x20.median()*100:+.2f}%)")
