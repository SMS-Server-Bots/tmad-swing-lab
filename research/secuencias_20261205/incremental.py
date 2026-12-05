"""¿Aportan F2 y F5 algo distinto a la regla en papel SOBREEXT_JOVEN? (solo jóvenes)"""
import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
VW = m.pivot(index="date", columns="ticker", values="vw").sort_index().reindex(index=C.index, columns=C.columns)
J = pd.read_pickle("/home/claude/izz/edad.pkl")["JOVEN"]
z20 = np.log(C / C.shift(20)) / (sig * np.sqrt(20)); up, dn = lr > 0, lr < 0
day = C / C.shift(1) - 1
sob = ((day >= 0.07) & (vr >= 3) & (C < VW) & liq).fillna(False)
fail = ((dz >= 1) & (vr >= 2) & (C < VW)).fillna(False)
def within(c, k):       # hubo c en las k sesiones previas (sin contar hoy)
    acc = c.shift(1).fillna(False).astype(bool)
    for i in range(2, k + 1): acc |= c.shift(i).fillna(False).astype(bool)
    return acc
J = J & liq
study("Primer fallo (≥1σ, vol ≥2×, bajo VWAP) en joven", fail & ~within(fail, 10) & J, sign=-1)
study("Segundo fallo en joven", fail & within(fail, 10) & J, sign=-1)
study("Segundo fallo en joven SIN SOBREEXT hoy ni en 10 ses.", fail & within(fail, 10) & J & ~sob & ~within(sob, 10), sign=-1)
ru = V.where(up, 0).rolling(20).sum(); rd = V.where(dn, 0).rolling(20).sum()
acc = ((ru >= 2 * rd) & (z20.abs() < 0.5)).fillna(False)
study("Acumulación en joven", acc & J, sign=-1)
study("Acumulación en joven sin fallo ni SOBREEXT en 20 ses.", acc & J & ~within(fail | sob, 20) & ~fail, sign=-1)
first = acc & ~acc.shift(1).fillna(False).astype(bool)      # primer día en que se cumple (evita contar la misma racha)
study("Acumulación en joven, solo el PRIMER día", first & J, sign=-1)
study("Acumulación en joven, primer día, sin fallos en 20 ses.", first & J & ~within(fail | sob, 20) & ~fail, sign=-1)
