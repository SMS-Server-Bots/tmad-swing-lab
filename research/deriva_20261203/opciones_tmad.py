"""Para el efecto robusto (subida ≥ 3σ con volumen ≥ 3× y cierre débil → cae después):
1) criterio de opciones: P(cae ≥ 1σ del propio valor en 20/60 cierres) frente a un valor líquido cualquiera;
2) ¿qué añade TMAD? (eventos desde el 30/07/2026 con foto del Scanner ese día): dentro/fuera del universo TMAD y
   cortes fijados de antemano: CALL SURGE (z ≥ 2), GEX < 0, momentum alto, OI nuevo de calls."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from swing_lab import top10 as T, data as D, history as H
from swing_lab.store import build

E = pd.read_pickle("/tmp/deriva_E.pkl")
m = pd.read_pickle("/home/claude/data/massive/all.pkl"); m = m[m.ticker.str.fullmatch(r"[A-Z]{1,5}")]
C = m.pivot(index="date", columns="ticker", values="c").sort_index(); V = m.pivot(index="date", columns="ticker", values="v").sort_index()
sig = np.log(C).diff().rolling(60, min_periods=60).std().shift(1)
liq = (C.shift(1) >= 5) & ((C * V).rolling(20, min_periods=20).mean().shift(1) >= 10e6) & sig.notna()
dates = list(C.index); di = {d: i for i, d in enumerate(dates)}
def falls(t, d, h):
    i = di[d]
    if i + h >= len(dates): return np.nan
    path = C[t].iloc[i:i + h + 1].values / C.at[d, t] - 1; s = sig.at[d, t] * np.sqrt(h)
    return float(np.nanmax(-path) >= s) if np.isfinite(s) else np.nan
U = E[(E.side == "SUBE") & ~E.strong].copy()
U["dn20"] = [falls(t, d, 20) for t, d in zip(U.ticker, U.date)]; U["dn60"] = [falls(t, d, 60) for t, d in zip(U.ticker, U.date)]
b = []
for d in dates[61:len(dates) - 60:5]:
    i = di[d]; ok = liq.loc[d]
    for h in (20, 60):
        path = C.iloc[i:i + h + 1].loc[:, ok] / C.loc[d, ok] - 1; s = sig.loc[d, ok] * np.sqrt(h)
        b.append((h, ((-path).max() >= s).mean()))
B = pd.DataFrame(b, columns=["h", "p"]).groupby("h").p.mean()
print(f"Subida con cierre débil (n {len(U)}): cae ≥ 1σ en 20 cierres {U.dn20.mean():.0%} (base {B[20]:.0%}); en 60 cierres {U.dn60.mean():.0%} (base {B[60]:.0%})")

he, _ = H.load("/home/claude/hc"); s = build(D.load_eod("/x", None, he))
f = s[["ticker", "trade_date", "otm_call_volume_z", "gex_sign", "momentum_score", "rvol"]].rename(columns={"trade_date": "date"})
A = E[E.side == "SUBE"].merge(f, on=["ticker", "date"], how="left")
A = A[A.date >= "2026-07-30"]
A["tmad"] = A.otm_call_volume_z.notna()
print(f"\nSubidas ≥ 3σ con volumen desde el 30/07: {len(A)} ({A.tmad.mean():.0%} en el universo TMAD)")
def line(lab, e):
    w = e.dropna(subset=["x20"]).assign(wk=lambda x: pd.to_datetime(x.date).dt.to_period("W")).groupby("wk").x20.mean()
    print(f"  {lab:<40} n={len(e):>4}  20d {e.x20.mean()*100:+.2f}% (t {T.nw_t(w.values, 4):+.1f}, mediana {e.x20.median()*100:+.2f}%)")
for weak in (False, True):
    a = A[A.strong != weak] if True else A
    a = A[~A.strong] if weak else A
    print(f"\n{'Solo cierre débil' if weak else 'Todas las subidas'}:")
    line("en universo TMAD", a[a.tmad]); line("fuera de TMAD", a[~a.tmad])
    t = a[a.tmad]
    line("TMAD y CALL SURGE (z ≥ 2)", t[t.otm_call_volume_z >= 2]); line("TMAD sin CALL SURGE", t[t.otm_call_volume_z < 2])
    line("TMAD y GEX < 0", t[t.gex_sign < 0]); line("TMAD y GEX ≥ 0", t[t.gex_sign >= 0])
    q = t.momentum_score.median(); line("TMAD momentum alto", t[t.momentum_score > q]); line("TMAD momentum bajo", t[t.momentum_score <= q])
U.to_csv("research/deriva_20261203/subidas_cierre_debil.csv", index=False)
