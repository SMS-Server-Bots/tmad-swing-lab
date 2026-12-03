"""Igual que estudio.py pero sin mirar el futuro: un día cuenta como «resultados» si hubo un candidato del detector
(máximo de volumen propio en ±25 sesiones) entre 56–70 o 119–133 sesiones ANTES. Solo eventos con ≥ 135 sesiones de
historia (desde ~junio 2025) para que los dos grupos sean comparables."""
import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
E = pd.read_pickle("/home/claude/izz/resultados_v3.pkl")           # todos los candidatos (sin filtro de periodicidad)
pos = {d: i for i, d in enumerate(C.index)}
CAND = pd.DataFrame(False, index=C.index, columns=C.columns)
for d, t in zip(E.date, E.ticker): CAND.at[d, t] = True
past = pd.DataFrame(False, index=C.index, columns=C.columns)
for lo, hi in ((56, 70), (119, 133)):
    acc = CAND.shift(lo).fillna(False).astype(bool)
    for k in range(lo + 1, hi + 1):
        acc |= CAND.shift(k).fillna(False).astype(bool)
    past |= acc
ok = pd.Series(np.arange(len(C.index)) >= 135, index=C.index)
EARN = past & ok.values[:, None]
NOT = ~past & ok.values[:, None]
pd.to_pickle({"EARN": EARN, "NOT": NOT}, "/home/claude/izz/EARN_causal.pkl")
VW = m.pivot(index="date", columns="ticker", values="vw").sort_index().reindex(index=C.index, columns=C.columns)
aux = pd.read_pickle("/home/claude/izz/det_aux.pkl"); vri, gapz = aux["vri"], aux["gapz"]
spike = (vri >= 1.5) & (gapz.abs() >= 1) & liq
print("días con pico (volumen propio ≥ 1,5× y hueco ≥ 1σ) desde jun-2025:", int((spike & ok.values[:, None]).sum().sum()),
      "| con pico un trimestre antes:", int((spike & EARN).sum().sum()))
day = C / C.shift(1) - 1
sob = (day >= 0.07) & (vr >= 3) & (C < VW) & liq
spk = (dz >= 3) & (vr >= 3) & (cl < 0.7) & liq
print("\n¿Las subidas que se desinflan son de resultados? (lectura bajista: + = cae frente a pares)")
study("SOBREEXTENSION con pico un trimestre antes (resultados)", sob & EARN, sign=-1)
study("SOBREEXTENSION sin pico un trimestre antes (otra cosa)", sob & NOT, sign=-1)
study("SPIKE_FADE con pico un trimestre antes", spk & EARN, sign=-1)
study("SPIKE_FADE sin pico un trimestre antes", spk & NOT, sign=-1)
print("\nDespués de un día con pico, según la reacción (exceso sin cambiar de signo)")
up, dn = gapz >= 1, gapz <= -1
typ = {"hueco al alza que AGUANTA": up & (C >= VW) & (cl >= 0.5), "hueco al alza que se DESINFLA": up & (C < VW),
       "hueco a la baja que SIGUE": dn & (C <= VW) & (cl <= 0.5), "hueco a la baja que RECUPERA": dn & (C > VW)}
for lab, c in typ.items():
    study("resultados: " + lab, c & spike & EARN)
    study("otra cosa:  " + lab, c & spike & NOT)
