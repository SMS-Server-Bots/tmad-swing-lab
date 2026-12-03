import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
X = pd.read_pickle("/home/claude/izz/edad.pkl"); J, VET = X["JOVEN"], X["VET"]
VW = m.pivot(index="date", columns="ticker", values="vw").sort_index().reindex(index=C.index, columns=C.columns)
day = C / C.shift(1) - 1
spk = (dz >= 3) & (vr >= 3) & (cl < 0.7) & liq
q20 = np.log(C / C.shift(20)).where(liq).rank(axis=1, pct=True)
deb = (dz >= 1) & (vr >= 2) & (cl < 0.7) & liq & ((q20 <= 0.2) | (q20 >= 0.8)) & ~spk
hold = (day >= 0.07) & (vr >= 3) & (C >= VW) & liq
for lab, c in {"SPIKE_FADE": spk, "DEBILIDAD": deb, "subida ≥7 % con volumen que AGUANTA": hold}.items():
    study(f"{lab} · JOVEN", c & J, sign=-1)
    study(f"{lab} · VETERANO", c & VET, sign=-1)
samp = pd.Series(np.arange(len(C.index)) % 5 == 0, index=C.index).values[:, None]
study("base JOVEN (todos los días, 1 de cada 5)", J & liq & samp, sign=-1)
