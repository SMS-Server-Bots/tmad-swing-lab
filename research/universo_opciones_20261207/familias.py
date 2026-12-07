"""Lo ya encontrado, repetido DENTRO del universo con opciones (exceso frente a pares que también tienen opciones)."""
import sys
sys.path.insert(0, "research/universo_opciones_20261207")
from motor_u import *
VW = m.pivot(index="date", columns="ticker", values="vw").sort_index().reindex(index=C.index, columns=C.columns)
X = pd.read_pickle("/home/claude/izz/edad.pkl"); J, VET = X["JOVEN"], X["VET"]
day = C / C.shift(1) - 1
spk = (dz >= 3) & (vr >= 3) & (cl < 0.7) & liq
sob = (day >= 0.07) & (vr >= 3) & (C < VW) & liq
hold = (day >= 0.07) & (vr >= 3) & (C >= VW) & liq
q20 = np.log(C / C.shift(20)).where(liq).rank(axis=1, pct=True)
deb = (dz >= 1) & (vr >= 2) & (cl < 0.7) & liq & ((q20 <= 0.2) | (q20 >= 0.8)) & ~spk
fail = ((dz >= 1) & (vr >= 2) & (C < VW)).fillna(False)
prev = fail.shift(1).fillna(False).astype(bool)
for k in range(2, 11): prev |= fail.shift(k).fillna(False).astype(bool)
f2 = fail & prev & liq
print("Exceso SIN cambiar de signo (+ = sube frente a pares con opciones)")
for lab, c in {"SPIKE_FADE": spk, "SOBREEXTENSION": sob, "Subida ≥7 % con volumen que AGUANTA": hold, "DEBILIDAD": deb,
               "Segundo fallo en 10 sesiones": f2}.items():
    study(lab, c)
    study("   · jóvenes", c & J)
    study("   · veteranos", c & VET)
gapz = np.log(O / C.shift(1)) / sig
for lab, c in {"Hueco ≥ +1σ que aguanta (≥ VWAP, mitad alta)": (gapz >= 1) & (C >= VW) & (cl >= 0.5),
               "Hueco ≥ +1σ que se desinfla (< VWAP)": (gapz >= 1) & (C < VW),
               "Hueco ≤ −1σ que sigue (≤ VWAP, mitad baja)": (gapz <= -1) & (C <= VW) & (cl <= 0.5),
               "Hueco ≤ −1σ que recupera (> VWAP)": (gapz <= -1) & (C > VW)}.items():
    study(lab, c & liq & (vr >= 1.5))
