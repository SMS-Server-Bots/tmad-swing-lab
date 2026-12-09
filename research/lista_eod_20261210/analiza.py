"""Análisis de senales_2y.csv.gz: MOVE_TREND por lado, año, régimen y marcas. t por día de señal (Newey-West, lag 10)."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, "/home/claude/tmad-swing-lab")
from swing_lab.gex_strike_track import nw_t

T = pd.read_csv("/home/claude/tmad-swing-lab/research/lista_eod_20261210/senales_2y.csv.gz")
T["mes"] = T.S.str[:7]
T["exc"] = T.pes - T.spy_lado          # frente al SPY en el mismo lado y ventana (aprox.)
T["sobre_ing"] = T.pes - T.ing          # frente a entrar sin ruptura y aguantar 10 sesiones

def line(g, et, col="pes"):
    x = g[g.entra & g[col].notna()]
    if len(x) < 30: return f"{et:<58} n {len(x):>5} (pocas)"
    by = x.groupby("S")[col].mean()
    return (f"{et:<58} n {len(x):>5} | media {x[col].mean()*100:+6.2f} % | mediana {x[col].median()*100:+6.2f} % | "
            f"gana {(x[col]>0).mean()*100:3.0f} % | t {nw_t(by.values, 10):+.1f} ({len(by)} días)")

print(f"periodo {T.S.min()} – {T.S.max()} | señales {len(T)} | entran {int(T.entra.sum())}")
for col, et in (("pes", "MOVE_TREND pesimista"), ("neu", "MOVE_TREND neutra"), ("ing", "Ingenua (apertura, 10 ses.)"),
                ("spy_lado", "SPY en el mismo lado"), ("exc", "pesimista − SPY"), ("sobre_ing", "pesimista − ingenua")):
    print(line(T, et, col))
print()
for side, g in T.groupby("side"):
    print(f"--- {side}")
    for col, et in (("pes", "pesimista"), ("neu", "neutra"), ("ing", "ingenua"), ("exc", "pesimista − SPY")):
        print(line(g, f"  {et}", col))
print("\nPor trimestre (pesimista):")
T["tri"] = pd.PeriodIndex(T.S, freq="Q").astype(str)
for q, g in T.groupby("tri"):
    print(line(g, f"  {q} ({g.side.value_counts().to_dict()})"))

def marca(g, mask, et):
    print(line(g[mask], f"  {et} SÍ"), "\n" + line(g[~mask], f"  {et} NO"))

for side in ("SHORT", "LONG"):
    g = T[T.side == side].copy()
    print(f"\n=== MARCAS en {side} (pesimista)")
    marca(g, g.joven.astype(bool), "joven")
    d = g[g.diluye.notna()]; marca(d, d.diluye.astype(bool), "dilución 90 d")
    marca(g, (g.joven.astype(bool)) & (g.diluye.fillna(False).astype(bool)), "joven Y dilución")
    r = g[g.resultados.notna()]; marca(r, r.resultados.astype(bool), "resultados en la ventana")
    marca(g, g.mom_pct >= 0.8, "momentum 20 d en el 20 % alto")
    marca(g, g.mom_pct <= 0.2, "momentum 20 d en el 20 % bajo")
    marca(g, g.calma, "mercado alcista tranquilo (SPY>media50, vol baja)")
    marca(g, (g.dia_sig >= 1) & (g.vol_x >= 2) & (g.cierre_rango < 0.7), "subida ≥1σ, vol ≥2× y cierre débil (fallo)")
    marca(g, (g.dia_sig <= -1) & (g.vol_x >= 2), "caída ≥1σ con vol ≥2×")
    marca(g, g.cierre_rango >= 0.8 if side == "LONG" else g.cierre_rango <= 0.2, "cierre en el extremo a favor")
    marca(g, g.vol_x >= 2, "volumen ≥ 2× el día de señal")
