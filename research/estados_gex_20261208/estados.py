"""ESTADOS de varios días (idea de Raul, 08/12/2026): «el GEX se calienta + OI», cambios de régimen de gamma. Definidos antes
de mirar. Datos: GEX y OI por strike de la primera pasada de cada día (~427 valores/día, 92 días, 22/07–02/12).
Inclinación de gamma = Σ(GEX calls + GEX puts) / Σ(|GEX calls| + |GEX puts|) ∈ [−1, 1].
E1 calentamiento alcista: inclinación sube 3 días seguidos, OI de calls +3 % en 3 días, precio plano (|ret 3d| < 0,5σ√3)
E2 calentamiento bajista: inclinación baja 3 días seguidos, OI de puts +3 % en 3 días, precio plano
E3 paso a gamma negativa: media de 2 días previos ≥ +0,1 y hoy ≤ −0,1 · E4 paso a gamma positiva: al revés
E5 gamma muy negativa persistente: ≤ −0,3 tres días seguidos
Entrada: precio de la foto (mañana del día d). Resultado: cierre d+5 y d+20 frente a la media de la misma pasada (dirección)
y movimiento realizado: desviación de los retornos diarios d+1…d+5 en σ de 60 días, frente a la media de la pasada (tamaño).
Descubrir ≤ 30/09, confirmar ≥ 01/10. Régimen: SPY sobre/bajo su media de 50 sesiones."""
import sqlite3, glob, sys
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from swing_lab.gex_strike_track import nw_t
g = pd.read_sql("select ticker, day, avg(spot) spot, sum(cg + pg) ng, sum(abs(cg) + abs(pg)) ag, sum(co) coi, sum(po) poi "
                "from k group by ticker, day", sqlite3.connect("/home/claude/izz/gexres.sqlite"))
g = g[(g.ag > 0) & (g.spot >= 3)].sort_values(["ticker", "day"])
g["tilt"] = g.ng / g.ag
G = lambda c, k=1: g.groupby("ticker")[c].shift(k)
# precios
m = pd.read_pickle("/home/claude/data/massive/all.pkl")[["date", "ticker", "c"]]
ex = pd.concat(pd.read_csv(f, usecols=["date", "ticker", "c"]) for f in glob.glob("/tmp/labtest2/massive/grouped_daily_2026-1[12].csv.gz"))
m = pd.concat([m, ex]).drop_duplicates(["date", "ticker"], keep="last")
m = m[m.ticker.isin(set(g.ticker) | {"SPY"})]
Cl = m.pivot(index="date", columns="ticker", values="c").sort_index()
lr = np.log(Cl).diff(); sig = lr.rolling(60, min_periods=40).std().shift(1)
cal = list(Cl.index); pos = {d: i for i, d in enumerate(cal)}
g = g[g.day.isin(pos)]
g["sig"] = [sig.at[d, t] if t in sig.columns else np.nan for t, d in zip(g.ticker, g.day)]
def fut(t, d, k):
    i = pos[d] + k
    return Cl.iat[i, Cl.columns.get_loc(t)] if i < len(cal) and t in Cl.columns else np.nan
for k in (5, 20):
    g[f"r{k}"] = np.clip([fut(t, d, k) / p - 1 for t, d, p in zip(g.ticker, g.day, g.spot)], -0.6, 1.5)
    g[f"x{k}"] = g[f"r{k}"] - g.groupby("day")[f"r{k}"].transform("mean")
def rv(t, d):
    i = pos[d]
    if i + 5 >= len(cal) or t not in lr.columns: return np.nan
    return lr.iloc[i + 1:i + 6, lr.columns.get_loc(t)].std()
g["mov"] = [rv(t, d) / s if s and np.isfinite(s) else np.nan for t, d, s in zip(g.ticker, g.day, g.sig)]
g["xmov"] = g.mov - g.groupby("day").mov.transform("mean")
spy = Cl["SPY"]; reg = (spy > spy.rolling(50).mean()).map({True: "SPY alcista", False: "SPY bajista"})
g["regimen"] = g.day.map(reg)
up3 = (g.tilt > G("tilt")) & (G("tilt") > G("tilt", 2)) & (G("tilt", 2) > G("tilt", 3))
dn3 = (g.tilt < G("tilt")) & (G("tilt") < G("tilt", 2)) & (G("tilt", 2) < G("tilt", 3))
flat = (np.log(g.spot / G("spot", 3)).abs() < 0.5 * g.sig * np.sqrt(3))
S = {"E1 calentamiento alcista (calls)": up3 & (g.coi / G("coi", 3) - 1 >= 0.03) & flat,
     "E2 calentamiento bajista (puts)": dn3 & (g.poi / G("poi", 3) - 1 >= 0.03) & flat,
     "E3 paso a gamma negativa": ((G("tilt") + G("tilt", 2)) / 2 >= 0.1) & (g.tilt <= -0.1),
     "E4 paso a gamma positiva": ((G("tilt") + G("tilt", 2)) / 2 <= -0.1) & (g.tilt >= 0.1),
     "E5 gamma muy negativa 3 días": (g.tilt <= -0.3) & (G("tilt") <= -0.3) & (G("tilt", 2) <= -0.3),
     "(control) inclinación sube 3 días sin más": up3, "(control) inclinación baja 3 días sin más": dn3}
g["fase"] = np.where(g.day <= "2026-09-30", "descubre", "confirma")
def rep(e, lab):
    out = [f"{lab:<44} n {len(e):>4}"]
    for col, h in (("x5", 1), ("x20", 4), ("xmov", 1)):
        parts = []
        for f in ("descubre", "confirma"):
            d = e[e.fase == f].groupby("day")[col].mean().dropna()
            parts.append(f"{d.mean()*(100 if col != 'xmov' else 1):+.2f}{'%' if col != 'xmov' else 'σ'} (t {nw_t(d.values, h):+.1f})" if len(d) >= 8 else "—")
        out.append(f"{col}: " + " / ".join(parts))
    print("  ".join(out))
print("Dirección (x5, x20: exceso frente a la pasada) y TAMAÑO del movimiento (xmov: volatilidad de los 5 días siguientes en σ, "
      "frente a la pasada). Cada celda: descubrimiento (≤ 30/09) / confirmación (≥ 01/10)\n")
for lab, c in S.items():
    e = g[c.fillna(False)]
    rep(e, lab)
    for rg in ("SPY alcista", "SPY bajista"):
        rep(e[e.regimen == rg], f"   · {rg}")
g.to_pickle("/home/claude/izz/estados_gex.pkl")
print("\nrégimen: días SPY alcista", int((reg.loc[sorted(set(g.day))] == "SPY alcista").sum()), "| bajista", int((reg.loc[sorted(set(g.day))] == "SPY bajista").sum()))
