"""Robustez de la celda confirmada: valor FUERTE (20 % con mejor tendencia de 20 días en el universo con opciones) con día de
volumen 2–3× en régimen SPY sobre su media de 50 y volatilidad del SPY baja. Exceso frente a pares con opciones."""
import sys
sys.path.insert(0, "research/universo_opciones_20261207")
from motor_u import *
spy = m[m.ticker == "SPY"].set_index("date").c.sort_index().reindex(C.index)
vol = np.log(spy).diff().rolling(20).std(); med = vol.rolling(250, min_periods=120).median()
up = spy > spy.rolling(50).mean(); calm = vol < med
REG = {"SPY↑ vol baja": up & calm, "SPY↑ vol alta": up & ~calm, "SPY↓": ~up & med.notna(), "sin filtro": pd.Series(True, index=C.index)}
q20 = np.log(C / C.shift(20)).where(liq).rank(axis=1, pct=True)
strong = q20 >= 0.8
for rg, mask in REG.items():
    M_ = pd.DataFrame(np.broadcast_to(mask.fillna(False).values[:, None], C.shape), index=C.index, columns=C.columns)
    print(f"\n[{rg}]")
    study("fuerte + volumen 2–3×", strong & (vr >= 2) & (vr < 3) & liq & M_)
    if rg == "SPY↑ vol baja":
        study("fuerte + volumen ≥ 2×", strong & (vr >= 2) & liq & M_)
        study("fuerte + volumen ≥ 3×", strong & (vr >= 3) & liq & M_)
        study("muy fuerte (10 %) + volumen 2–3×", (q20 >= 0.9) & (vr >= 2) & (vr < 3) & liq & M_)
        study("fuerte SIN volumen (vol < 1,2×) [placebo]", strong & (vr < 1.2) & liq & M_)
        study("fuerte + volumen 2–3× y cierre en la mitad alta", strong & (vr >= 2) & (vr < 3) & (cl >= 0.5) & liq & M_)
        ev = (strong & (vr >= 2) & (vr < 3) & liq & M_).fillna(False)
        st = ev.stack(); st = st[st]; keep = pd.DataFrame(False, index=C.index, columns=C.columns); last = {}; pos = {d: i for i, d in enumerate(C.index)}
        for d, t in st.index:
            if t not in last or pos[d] - last[t] >= 20: keep.at[d, t] = True; last[t] = pos[d]
        rows, _ = study("   una por valor cada 20 sesiones", keep)
        rr = np.array([(C.shift(-60) / O.shift(-1) - 1).at[d, t] for d, t in zip(rows.date, rows.ticker)]); rr = rr[np.isfinite(rr)]
        print(f"   absoluto 60 ses.: media {rr.mean()*100:+.1f} %, mediana {np.median(rr)*100:+.1f} %, sube {np.mean(rr>0)*100:.0f} % (n {len(rr)})")
        r = rows.dropna(subset=["x60"]).copy(); r["q"] = pd.to_datetime(r.date).dt.to_period("Q")
        print("   por trimestre (60 ses.):", r.groupby("q").x60.agg(["count", "mean"]).assign(mean=lambda d: (d["mean"]*100).round(1)).T.to_string())
