"""Estructuras del flujo del Scanner aún no probadas (03/12/2026, fijadas antes de mirar). Universo TMAD, 22/07–20/11/2026,
entrada en la apertura siguiente, referencia de igual volatilidad y tamaño. Signo + = a favor de la lectura indicada.
F1 CALL SURGE (z ≥ 2) tres sesiones seguidas → SUBE (acumulación sostenida)
F2 PUT SURGE tres sesiones seguidas → BAJA
F3 F1 con el precio quieto esos 3 días (|retorno 3d| < 1σ·√3) → SUBE (acumulación discreta)
F4 momentum en el 10 % más alto + CALL SURGE → BAJA (euforia; el flujo extremo suele girarse)
F5 momentum en el 10 % más alto + PUT SURGE → SUBE (coberturas en los líderes, como los puts nuevos)"""
import sys, io, contextlib
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
src = open("research/scanner_filtros_20261203/filtros.py").read().split('print("S1')[0]
with contextlib.redirect_stdout(io.StringIO()):
    exec(src)
c2, p2 = (cz >= 2), (pz >= 2)
c3 = c2 & c2.shift(1, fill_value=False) & c2.shift(2, fill_value=False)
p3 = p2 & p2.shift(1, fill_value=False) & p2.shift(2, fill_value=False)
r3 = np.log(C / C.shift(3)).abs() < sig * np.sqrt(3)
base = liq & win & intmad
study("F1 CALL SURGE 3 sesiones seguidas → sube", c3 & base, 1)
study("   CALL SURGE de un solo día (control) → sube", c2 & ~c2.shift(1, fill_value=False) & base, 1)
study("F2 PUT SURGE 3 sesiones seguidas → baja", p3 & base, -1)
study("   PUT SURGE de un solo día (control) → baja", p2 & ~p2.shift(1, fill_value=False) & base, -1)
study("F3 CALL SURGE 3 días con el precio quieto → sube", c3 & r3 & base, 1)
study("F4 momentum 10 % más alto + CALL SURGE → baja", (momq >= 0.9) & c2 & base, -1)
study("F5 momentum 10 % más alto + PUT SURGE → sube", (momq >= 0.9) & p2 & base, 1)
