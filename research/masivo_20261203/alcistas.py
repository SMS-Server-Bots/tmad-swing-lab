"""Buscando la contrapartida ALCISTA (para calls), fijado antes de mirar (03/12, 21:45). Signo + = sube más que sus pares.
P1 tendencia fuerte (20d en el 20 % más alto) + retroceso ≤ −1σ con volumen BAJO (≤ 0,8×) → sigue subiendo
P3 hundido (20d en el 20 % más bajo) + caída ≥ 1σ con volumen ≥ 2× que CIERRA en el 30 % alto del rango (martillo) → rebota
P5 hueco a la baja ≥ 2σ en la apertura que cierra por ENCIMA de la apertura (giro en el día) → sube
P6 subida ≥ 1σ con volumen ≥ 2× y cierre fuerte, en tendencia media (20d entre el 40 y el 80 %) → sigue
Y la versión amplia del efecto bajista visto en el mapa (para comprobar por años):
N1 subida ≥ 1σ con volumen ≥ 2× y cierre débil (< 70 %) en hundidos (20 % más bajo) → BAJA
N2 lo mismo en los más fuertes (20 % más alto) → BAJA"""
import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
r20 = np.log(C / C.shift(20)); q20 = r20.where(liq).rank(axis=1, pct=True)
gap = np.log(O / C.shift(1)) / sig
study("P1 tendencia fuerte + retroceso con volumen bajo", (q20 >= 0.8) & (dz <= -1) & (vr <= 0.8) & liq, 1)
study("P3 hundido + caída con volumen que cierra arriba", (q20 <= 0.2) & (dz <= -1) & (vr >= 2) & (cl >= 0.7) & liq, 1)
study("P5 hueco ≤ −2σ que cierra por encima de la apertura", (gap <= -2) & (C > O) & liq, 1)
study("P6 subida con volumen y cierre fuerte, tendencia media", (q20 >= 0.4) & (q20 <= 0.8) & (dz >= 1) & (vr >= 2) & (cl >= 0.7) & liq, 1)
print()
study("N1 subida con volumen, cierre débil, hundidos → baja", (q20 <= 0.2) & (dz >= 1) & (vr >= 2) & (cl < 0.7) & liq, -1)
study("N2 subida con volumen, cierre débil, fuertes → baja", (q20 >= 0.8) & (dz >= 1) & (vr >= 2) & (cl < 0.7) & liq, -1)
study("N1+N2 sin los eventos de SPIKE_FADE (< 3σ)", ((q20 <= 0.2) | (q20 >= 0.8)) & (dz >= 1) & (dz < 3) & (vr >= 2) & (cl < 0.7) & liq, -1)
