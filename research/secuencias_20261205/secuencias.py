"""Secuencias de varios días (propuesta de «fatiga» de la revisión de ChatGPT), definidas ANTES de mirar (05/12/2026).
Exceso SIN cambiar de signo (+ = sube frente a pares). Se exige t ≥ 3 y el mismo signo en los dos años para darla por buena.
F1 agotamiento alcista: 3 cierres al alza seguidos con volumen decreciente tras subir ≥ 2σ en 10 días (se espera −)
F2 segundo fallo: subida ≥ 1σ con volumen ≥ 2× y cierre bajo el VWAP, con otra igual en las 10 sesiones previas (−)
F3 capitulación agotada: 3 cierres a la baja con volumen decreciente tras caer ≥ 2σ en 10 días (+)
F4 pocket pivot: sobre la media de 50, sube con volumen > el mayor de los días bajistas de las 10 previas, cierre mitad alta (+)
F5 acumulación: 20 días con volumen en días alcistas ≥ 2× el de días bajistas y precio plano (|z20| < 0,5) (+)
F6 distribución: lo contrario (volumen bajista ≥ 2× el alcista) con precio plano (−)
F7 racha de 5 alzas (z5 ≥ 2) y F8 racha de 5 bajas (z5 ≤ −2): sin dirección previa (continuación o reversión)
"""
import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
VW = m.pivot(index="date", columns="ticker", values="vw").sort_index().reindex(index=C.index, columns=C.columns)
X = pd.read_pickle("/home/claude/izz/edad.pkl"); J, VET = X["JOVEN"], X["VET"]
z = lambda k: np.log(C / C.shift(k)) / (sig * np.sqrt(k))
up, dn = lr > 0, lr < 0
dec = (V < V.shift(1)) & (V.shift(1) < V.shift(2))
F = {}
F["F1 agotamiento alcista (−)"] = up & up.shift(1) & up.shift(2) & dec & (z(10) >= 2)
fail = (dz >= 1) & (vr >= 2) & (C < VW)
prev = fail.shift(1).fillna(False).astype(bool)
for k in range(2, 11): prev |= fail.shift(k).fillna(False).astype(bool)
F["F2 segundo fallo (−)"] = fail & prev
F["F3 capitulación agotada (+)"] = dn & dn.shift(1) & dn.shift(2) & dec & (z(10) <= -2)
vdn = V.where(dn)
maxdn = pd.concat([vdn.shift(k) for k in range(1, 11)]).groupby(level=0).max().reindex(C.index)
F["F4 pocket pivot (+)"] = (C > C.rolling(50).mean()) & up & (V > maxdn) & (cl >= 0.5)
ru = V.where(up, 0).rolling(20).sum(); rd = V.where(dn, 0).rolling(20).sum()
flat = z(20).abs() < 0.5
F["F5 acumulación (+)"] = (ru >= 2 * rd) & flat
F["F6 distribución (−)"] = (rd >= 2 * ru) & flat
r5u = up & up.shift(1) & up.shift(2) & up.shift(3) & up.shift(4); r5d = dn & dn.shift(1) & dn.shift(2) & dn.shift(3) & dn.shift(4)
F["F7 racha 5 alzas (?)"] = r5u & (z(5) >= 2)
F["F8 racha 5 bajas (?)"] = r5d & (z(5) <= -2)
for lab, c in F.items():
    c = c.fillna(False).astype(bool) & liq
    study(lab, c)
    study("   · jóvenes", c & J)
    study("   · veteranos", c & VET)
