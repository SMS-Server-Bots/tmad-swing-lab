"""Motor restringido al UNIVERSO CON OPCIONES (valores del escáner TMAD, 1.330, jul–dic 2026; aproximado para 2025):
liquidez, deciles de volatilidad/tamaño y referencia de pares SOLO dentro del universo. Importar ANTES que motor."""
import sys, sqlite3
import numpy as np, pandas as pd
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
import motor as M
UNI = sorted(r[0] for r in sqlite3.connect("/home/claude/hc/eod.sqlite").execute("select distinct ticker from snap"))
U = pd.DataFrame(np.broadcast_to(M.C.columns.isin(UNI)[None, :], M.C.shape), index=M.C.index, columns=M.C.columns)
M.liq = M.liq & U
M.key = M.sig.where(M.liq).rank(axis=1, pct=True).mul(10).clip(upper=9.999).apply(np.floor) * 3 + \
    M.dv.where(M.liq).rank(axis=1, pct=True).mul(3).clip(upper=2.999).apply(np.floor)
M._cache.clear()
from motor import *          # noqa: E402,F401  (nombres ya parcheados)
print(f"[universo con opciones: {int(M.C.columns.isin(UNI).sum())} valores en Massive; valor-días líquidos {int(M.liq.values.sum())}]")
