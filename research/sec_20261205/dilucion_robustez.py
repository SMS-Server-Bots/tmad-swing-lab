import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
import numpy as np, pandas as pd
from swing_lab.gex_strike_track import nw_t
D = pd.read_pickle("/home/claude/izz/dilucion.pkl")
def rep(R, lab):
    R = R.dropna(subset=["x20"]).copy(); R["wk"] = pd.to_datetime(R.date).dt.to_period("W")
    for c, name in (("pre", "con emisión previa"), ("pre_eff", "  · emisión efectiva (424B)"), ("pre_reg", "  · registro (S-1/S-3/F-1/F-3)"),
                    ("pre_pipe", "  · PIPE (8-K 3.02)"), ("nopre", "SIN nada previo")):
        x = R[~R.pre] if c == "nopre" else R[R[c]]
        w = x.groupby("wk").x20.mean()
        y1, y2 = x[x.date < "2025-11-25"].x20.mean(), x[x.date >= "2025-11-25"].x20.mean()
        one = x.sort_values("date").groupby("ticker").head(1).x20.mean()
        print(f"{lab:<22} {name:<32} n {len(x):>4} | {x.x20.mean()*100:+6.1f} % (t {nw_t(w.values, 4):+.1f}; año1 {y1*100:+.1f} / año2 {y2*100:+.1f};"
              f" mediana {x.x20.median()*100:+.1f}; cae {np.mean(x.x20<0)*100:.0f} %; 1 por valor {one*100:+.1f} %)")
rep(D["R1"], "SOBREEXT joven"); print(); rep(D["R2"], "Segundo fallo joven"); print(); rep(D["R3"], "SOBREEXT veterano")
