"""Eventos con mecanismo, fijados ANTES de mirar (03/12/2026, 21:30). Signo + = a favor de la lectura indicada.
A  SPIKE_FADE_V1 (congelado): horizonte largo 40/60 sesiones (¿sirve para puts a 3 meses?), entrada al cierre y a la apertura.
B  Capitulación con giro: retorno de 20 días en el 10 % más bajo + día de subida ≥ 1σ con volumen ≥ 2× → SUBE
   B0 placebo: el mismo 10 % más bajo sin condiciones (reversión genérica)
   B1 10 % más bajo + día de caída ≤ −1σ con volumen ≥ 2× (clímax vendedor) → SUBE
C  Reversión semanal: retorno de 5 días en el 10 % más bajo → SUBE; en el 10 % más alto → BAJA
D  Bajada ≥ 3σ con volumen ≥ 3× que RECUPERA (cierra en el 30 % alto del rango) → SUBE (espejo de SPIKE_FADE)
"""
import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *

r20 = np.log(C / C.shift(20)); r5 = np.log(C / C.shift(5))
q20 = r20.where(liq).rank(axis=1, pct=True); q5 = r5.where(liq).rank(axis=1, pct=True)
print("A) SPIKE_FADE_V1 a largo plazo (signo + = el valor va PEOR, lectura bajista)")
sf = (dz >= 3) & (vr >= 3) & (cl < 0.7) & liq
study("  entrada al cierre del día (regla congelada)", sf, -1, "close")
study("  entrada en la apertura siguiente", sf, -1, "open")
print("\nB) Capitulación (signo + = sube)")
study("  B  20d en el 10 % más bajo + subida ≥1σ con vol ≥2×", (q20 <= 0.1) & (dz >= 1) & (vr >= 2) & liq, 1)
study("  B0 placebo: 20d en el 10 % más bajo", (q20 <= 0.1) & liq, 1)
study("  B1 20d en el 10 % más bajo + caída ≤−1σ con vol ≥2×", (q20 <= 0.1) & (dz <= -1) & (vr >= 2) & liq, 1)
print("\nC) Reversión semanal")
study("  C  5d en el 10 % más bajo → sube", (q5 <= 0.1) & liq, 1)
study("  C' 5d en el 10 % más alto → baja", (q5 >= 0.9) & liq, -1)
print("\nD) Espejo de SPIKE_FADE (signo + = sube)")
study("  D  bajada ≥3σ, vol ≥3×, cierra en el 30 % alto", (dz <= -3) & (vr >= 3) & (cl >= 0.7) & liq, 1)
study("  D' bajada ≥3σ, vol ≥3×, cierra en mínimos (≤30 %)", (dz <= -3) & (vr >= 3) & (cl <= 0.3) & liq, 1)
