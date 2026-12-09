"""Segunda lectura: ¿qué parte funciona? Mismos valores y lado que MOVE_TREND, sin la mecánica de ruptura + stop
ajustado: entrar en la apertura siguiente y aguantar 5, 7 o 10 sesiones (con y sin stop de catástrofe a 3×ATR).
Exceso = resultado − beta(60 d) × SPY en el mismo lado y ventana (lo que daría la misma apuesta al mercado)."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, "/home/claude/tmad-swing-lab")
from swing_lab.gex_strike_track import nw_t

T = pd.read_csv("/home/claude/tmad-swing-lab/research/lista_eod_20261210/senales_2y.csv.gz")
T["b"] = T.beta.clip(0, 4).fillna(1.5)
for h in (5, 7):
    T[f"exc{h}"] = T[f"ing{h}"] - T.b * T[f"spy{h}"]
T["exc10"] = T.ing - T.b * T.spy_lado
T["tri"] = pd.PeriodIndex(T.S, freq="Q").astype(str)

def line(g, et, col, lag=7):
    x = g[g[col].notna()]
    if len(x) < 30: return f"{et:<60} n {len(x):>5} (pocas)"
    by = x.groupby("S")[col].mean()
    return (f"{et:<60} n {len(x):>5} | media {x[col].mean()*100:+6.2f} % | mediana {x[col].median()*100:+6.2f} % | "
            f"gana {(x[col]>0).mean()*100:3.0f} % | t {nw_t(by.values, lag):+.1f} ({len(by)} días)")

print(f"periodo {T.S.min()} – {T.S.max()} | señales {len(T)} | días {T.S.nunique()}")
print(line(T, "MOVE_TREND tal cual (ruptura + stop 2×ATR), pesimista", "pes", 10))
print(line(T, "MOVE_TREND tal cual, neutra", "neu", 10))
for h in (5, 7):
    print(line(T, f"Aguantar {h} sesiones (apertura siguiente)", f"ing{h}", h))
    print(line(T, f"Aguantar {h} con stop de catástrofe 3×ATR", f"cat{h}", h))
    print(line(T, f"  exceso sobre beta × SPY ({h} ses.)", f"exc{h}", h))
print(line(T, "Aguantar 10 sesiones", "ing", 10))
print(line(T, "  exceso sobre beta × SPY (10 ses.)", "exc10", 10))
for side, g in T.groupby("side"):
    print(f"\n--- {side}")
    for col, et, lag in (("ing7", "aguantar 7", 7), ("cat7", "7 con stop 3×ATR", 7), ("exc7", "exceso beta×SPY 7", 7), ("spy7", "SPY mismo lado 7", 7)):
        print(line(g, f"  {et}", col, lag))
print("\nPor trimestre: aguantar 7 / exceso 7")
for q, g in T.groupby("tri"):
    print(line(g, f"  {q} {g.side.value_counts().to_dict()}", "ing7"), "\n" + line(g, "     exceso", "exc7"))

def marca(g, mask, et, col="exc7"):
    print(line(g[mask], f"  {et} SÍ", col), "\n" + line(g[~mask], f"  {et} NO", col))

for side in ("SHORT", "LONG"):
    g = T[T.side == side]
    print(f"\n=== MARCAS en {side}: EXCESO a 7 sesiones sobre beta × SPY")
    marca(g, g.joven.astype(bool), "joven")
    d = g[g.diluye.notna()]; marca(d, d.diluye.astype(bool), "dilución 90 d")
    marca(g, g.joven.astype(bool) & g.diluye.fillna(False).astype(bool), "joven Y dilución")
    r = g[g.resultados.notna()]; marca(r, r.resultados.astype(bool), "resultados en la ventana")
    marca(g, g.mom_pct >= 0.8, "momentum 20 d alto (20 %)")
    marca(g, g.mom_pct <= 0.2, "momentum 20 d bajo (20 %)")
    marca(g, g.calma, "mercado alcista tranquilo")
    marca(g, (g.dia_sig >= 1) & (g.vol_x >= 2) & (g.cierre_rango < 0.7), "subida ≥1σ vol ≥2× cierre débil")
    marca(g, (g.dia_sig <= -1) & (g.vol_x >= 2), "caída ≥1σ con vol ≥2×")
    marca(g, g.cierre_rango >= 0.8, "cierre en el 20 % alto del rango")
    marca(g, g.cierre_rango <= 0.2, "cierre en el 20 % bajo del rango")
    marca(g, g.vol_x >= 2, "volumen ≥ 2×")
    marca(g, g.b >= 2, "beta ≥ 2")
