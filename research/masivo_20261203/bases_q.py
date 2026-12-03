"""Bases por quintil del retorno de 20 días (sin condiciones), para interpretar P1/N1/N2. Signo + = sube."""
import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
r20 = np.log(C / C.shift(20)); q20 = r20.where(liq).rank(axis=1, pct=True)
for lo, hi, lab in ((0, .2, "Q1 (20 % más bajo)"), (.2, .4, "Q2"), (.4, .6, "Q3"), (.6, .8, "Q4"), (.8, 1.01, "Q5 (20 % más alto)")):
    study(f"base {lab}", (q20 > lo) & (q20 <= hi) & liq, 1)
