"""¿P1 es por el volumen bajo o por cualquier caída en un valor fuerte? Signo + = sube."""
import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
r20 = np.log(C / C.shift(20)); q20 = r20.where(liq).rank(axis=1, pct=True)
Q5 = (q20 >= 0.8) & liq
study("Q5 + caída ≥1σ, volumen ≤ 0,8×", Q5 & (dz <= -1) & (vr <= 0.8), 1)
study("Q5 + caída ≥1σ, volumen 0,8–1,5×", Q5 & (dz <= -1) & (vr > 0.8) & (vr < 1.5), 1)
study("Q5 + caída ≥1σ, volumen ≥ 2×", Q5 & (dz <= -1) & (vr >= 2), 1)
study("Q5 + caída ≥2σ (cualquier volumen)", Q5 & (dz <= -2), 1)
study("Q5 + día plano (|z| < 0,5)", Q5 & (dz.abs() < 0.5), 1)
study("Q5 + subida ≥1σ (cualquier volumen y cierre)", Q5 & (dz >= 1), 1)
study("Q1 + caída ≥1σ (cualquier volumen)", (q20 <= 0.2) & liq & (dz <= -1), 1)
