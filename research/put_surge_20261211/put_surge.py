"""¿Anticipa algo el PUT SURGE (otm_put_volume_z ≥ 2 del Scanner) en los índices y cuando sale «en todo el mercado»?
11/12/2026, a raíz del tuit de Alessio (put surge en SPY/QQQ/DIA tras −3 % el 10/12). Scanner EOD jul–dic 2026,
cierres de Massive. Resultados del índice cierre → cierre a 1, 3 y 5 sesiones."""
import glob, sqlite3, sys
import numpy as np, pandas as pd
sys.path.insert(0, "/home/claude/tmad-swing-lab")
from swing_lab.gex_strike_track import nw_t
E = pd.read_sql("select trade_date d, ticker, otm_put_volume_z pz, otm_call_volume_z cz, session_type from snap", sqlite3.connect("/home/claude/hc/eod.sqlite"))
E["pz"] = pd.to_numeric(E.pz, errors="coerce"); E["cz"] = pd.to_numeric(E.cz, errors="coerce")
E = E.dropna(subset=["d"]).sort_values("session_type").drop_duplicates(["d", "ticker"], keep="last")
m = pd.concat([pd.read_pickle("/home/claude/data/massive/all.pkl")[["date", "ticker", "c"]]] +
              [pd.read_csv(f, usecols=["date", "ticker", "c"]) for f in sorted(glob.glob("/tmp/mdtest/grouped_daily_2026-1[12].csv.gz"))])
C = m.drop_duplicates(["date", "ticker"], keep="last").pivot(index="date", columns="ticker", values="c").sort_index()
cal = list(C.index)
def fwd(t, d, h):
    if d not in C.index: return np.nan
    i = cal.index(d)
    return C[t].iloc[i + h] / C[t].iloc[i] - 1 if i + h < len(cal) else np.nan
day = lambda t, d: (C.at[d, t] / C[t].iloc[cal.index(d) - 1] - 1) if d in C.index else np.nan
print("sesiones del Scanner:", E.d.nunique(), E.d.min(), "–", E.d.max())
print("\n1) Índices: días con PUT SURGE (z ≥ 2) frente al resto; resultado del propio índice")
for t in ("SPY", "QQQ", "DIA", "IWM"):
    g = E[E.ticker == t].copy()
    if g.empty: continue
    for h in (1, 3, 5): g[f"r{h}"] = [fwd(t, d, h) for d in g.d]
    g["hoy"] = [day(t, d) for d in g.d]
    s = g[g.pz >= 2]; o = g[g.pz < 2]
    print(f"  {t}: surge {len(s)} días (hoy {s.hoy.mean()*100:+.1f} % de media) | "
          + " | ".join(f"{h}d surge {s[f'r{h}'].mean()*100:+.2f} % vs resto {o[f'r{h}'].mean()*100:+.2f} %" for h in (1, 3, 5)))
    s2 = s[s.hoy < -0.01]
    if len(s2): print(f"       surge tras caer > 1 %: {len(s2)} días → " + " | ".join(f"{h}d {s2[f'r{h}'].mean()*100:+.2f} % (sube {(s2[f'r{h}']>0).mean()*100:.0f} %)" for h in (1, 3, 5)) + "  · " + ", ".join(s2.d))
print("\n2) «En todo el mercado»: % de valores del Scanner con PUT SURGE ese día → SPY después")
B = E.groupby("d").agg(br=("pz", lambda x: (x >= 2).mean()), n=("pz", "size"))
B = B[B.n >= 300]
for h in (1, 3, 5): B[f"r{h}"] = [fwd("SPY", d, h) for d in B.index]
B["hoy"] = [day("SPY", d) for d in B.index]
q = B.br.quantile(0.9)
hi = B[B.br >= q]; lo = B[B.br < q]
print(f"  días con amplitud en el 10 % alto (≥ {q*100:.1f} % de valores con surge): {len(hi)}; SPY ese día {hi.hoy.mean()*100:+.2f} %")
for h in (1, 3, 5):
    print(f"   {h}d: alta amplitud {hi[f'r{h}'].mean()*100:+.2f} % (sube {(hi[f'r{h}']>0).mean()*100:.0f} %) vs resto {lo[f'r{h}'].mean()*100:+.2f} % | "
          f"correlación amplitud→SPY {B.br.corr(B[f'r{h}'], method='spearman'):+.2f} (con el día de hoy {B.br.corr(B.hoy, method='spearman'):+.2f})")
print("   fechas de amplitud alta:", ", ".join(f"{d} ({r*100:+.1f} %→{x*100:+.1f} %)" for d, r, x in zip(hi.index, hi.hoy, hi.r1)))
# controlando por la caída del día: ¿la amplitud añade algo a «el SPY cayó hoy»?
dn = B[B.hoy < -0.01]
if len(dn) >= 6:
    a = dn[dn.br >= dn.br.median()]; b = dn[dn.br < dn.br.median()]
    print(f"\n3) Solo días en que el SPY cayó > 1 % ({len(dn)}): amplitud de surge alta vs baja → SPY 1d {a.r1.mean()*100:+.2f} % vs {b.r1.mean()*100:+.2f} %; 5d {a.r5.mean()*100:+.2f} % vs {b.r5.mean()*100:+.2f} %")
