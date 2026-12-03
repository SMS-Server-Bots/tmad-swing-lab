"""Descompone las dos relaciones OI×precio del barrido en cuadrantes (precio 5 días ↑/↓ × OI de puts/calls 5 días ↑/↓).
Para cada cuadrante: P(sube ≥ 1σ en 20 cierres), P(baja ≥ 1σ), dirección media, en cada mitad del periodo."""
import sys, importlib.util, io, contextlib
import numpy as np, pandas as pd
sys.path.insert(0, ".")
src = open("research/barrido_20261203/barrido.py").read().split("res = []")[0]
with contextlib.redirect_stdout(io.StringIO()):
    exec(src)
X["upm"], X["dnm"] = X.up20 >= 1, (X.mag20 >= 1) & (X.up20 < X.mag20)   # dn20 = mag si no es up
X["dn20"] = X.up20 - X.dir20; X["dnm"] = X.dn20 >= 1
for side, col in (("PUTS", "d5_put_oi"), ("CALLS", "d5_call_oi")):
    x = X.dropna(subset=[col, "ret5_oi", "dir20"]).copy()
    q = x.groupby("day")[col].transform(lambda v: v.rank(pct=True))
    x["oi"] = np.select([q >= 0.8, q <= 0.2], ["OI ↑ fuerte", "OI ↓ fuerte"], "OI normal")
    x["px"] = np.where(x.ret5_oi > 0, "precio ↑", "precio ↓")
    x["mitad"] = np.where(x.day < half, "1ª", "2ª")
    t = x.groupby(["px", "oi", "mitad"]).agg(n=("dir20", "size"), sube=("upm", "mean"), baja=("dnm", "mean"), dir=("dir20", "mean"))
    print(f"\n== {side}: 5 días ==\n", t.round(3).unstack("mitad").to_string())
