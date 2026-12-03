"""La familia CALL FADE (volumen de calls OTM hundido, z ≤ −2) aparece 4 veces entre las 20 mejores a 20 sesiones, siempre
negativa en descubrimiento y 3 de 4 en confirmación. Comprobación: sola, por mes, por ventanas y con controles."""
import sys, io, contextlib
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
src = open("research/combinatoria_20261203/combinatoria.py").read().split("combos = [")[0]
with contextlib.redirect_stdout(io.StringIO()):
    exec(src)
def show(lab, m):
    out = [f"{lab:<44}"]
    for h in (5, 20):
        for wl, wm in (("desc", DISC), ("conf", CONF[h])):
            y = P[m & wm.values].dropna(subset=[f"x{h}"])
            out.append(f"{h}d {wl} {y[f'x{h}'].mean()*100:+.2f}% (med {y[f'x{h}'].median()*100:+.2f}, n {len(y)})")
    print("  ".join(out))
cf = P["CALL FADE"].values
show("CALL FADE (z ≤ −2)", cf)
show("CALL z entre −2 y −1", (P.date.notna()).values & False)
cz = F["otm_call_volume_z"].stack().reindex(pd.MultiIndex.from_arrays([P.date, P.ticker])).values
show("call z ≤ −1,5", cz <= -1.5)
show("call z ≤ −2,5", cz <= -2.5)
show("CALL FADE sin PUT FADE", cf & ~P["PUT FADE"].values)
show("PUT FADE (control)", P["PUT FADE"].values)
show("CALL FADE + CORE ↑", cf & P["CORE ↑"].values)
show("CALL FADE + CORE ↓", cf & P["CORE ↓"].values)
y = P[cf].dropna(subset=["x20"])
print("\nCALL FADE por mes (20 ses.):", (y.groupby(y.date.str[:7]).x20.agg(["size", "mean"]).assign(mean=lambda d: (d["mean"] * 100).round(2))).to_dict("index"))
print("Frecuencia: %.1f %% de los valor-días TMAD; tickers distintos %d" % (cf.mean() * 100, P[cf].ticker.nunique()))
print("Los más frecuentes:", P[cf].ticker.value_counts().head(12).to_dict())
