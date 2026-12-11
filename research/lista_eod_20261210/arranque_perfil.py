"""¿Mejora el «arranque con objetivo» si el perfil de opciones acompaña la dirección? (96 sesiones con fotos horarias)
Perfil el día de la señal (Scanner EOD): flujo de calls/puts (z de volumen OTM) y GEX total. A favor = arranque alcista con
calls activas (cz ≥ 1) o arranque bajista con puts activas (pz ≥ 1); en contra = lo opuesto."""
import sqlite3, sys
import numpy as np, pandas as pd
sys.path.insert(0, "/home/claude/tmad-swing-lab")
from swing_lab.gex_strike_track import nw_t
X = pd.read_csv("arranque_horario.csv.gz")
E = pd.read_sql("select trade_date S, ticker t, otm_put_volume_z pz, otm_call_volume_z cz, total_gex gex, session_type from snap", sqlite3.connect("/home/claude/hc/eod.sqlite"))
for c in ("pz", "cz", "gex"): E[c] = pd.to_numeric(E[c], errors="coerce")
E = E.sort_values("session_type").drop_duplicates(["S", "t"], keep="last")
X = X.merge(E[["S", "t", "pz", "cz", "gex"]], on=["S", "t"], how="left")
X["flujo_a_favor"] = ((X.side > 0) & (X.cz >= 1)) | ((X.side < 0) & (X.pz >= 1))
X["flujo_en_contra"] = ((X.side > 0) & (X.pz >= 1)) | ((X.side < 0) & (X.cz >= 1))
def line(g, et):
    by = g.groupby("S").ret.mean()
    return f"  {et:<44} n {len(g):>5} | media {g.ret.mean()*100:+.2f} % (t {nw_t(by.values, 5):+.1f}) | llega al objetivo {g.gana_obj.mean()*100:.0f} %"
for lim, g in X[X.pz.notna()].groupby("lim"):
    print(f"límite {lim}")
    print(line(g, "todos"))
    print(line(g[g.flujo_a_favor], "flujo de opciones a favor del arranque"))
    print(line(g[g.flujo_en_contra], "flujo en contra"))
    print(line(g[~g.flujo_a_favor & ~g.flujo_en_contra], "flujo neutro"))
    print(line(g[g.gex > 0], "GEX total positivo"))
    print(line(g[g.gex < 0], "GEX total negativo"))
