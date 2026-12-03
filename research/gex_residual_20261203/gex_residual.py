"""GEX residual (propuesta n.º 1 de la revisión de ChatGPT, 03/12/2026): separar el cambio del GEX en
  · parte por OI NUEVO   = γ_unit(hoy) × (OI hoy − OI ayer)      (dinero que entra o sale)
  · parte MECÁNICA      = (γ_unit(hoy) − γ_unit(ayer)) × OI ayer  (precio, IV y tiempo sobre las posiciones que ya había)
con γ_unit = GEX/OI de cada strike y lado (calls positivas, puts negativas en el payload de TMAD). Por valor y día:
  NEW_NET  = Σ (ΔG_new calls + ΔG_new puts) / Σ|GEX ayer|   (signo + = entra más gamma de calls que de puts)
  NEW_CALL = Σ ΔG_new calls / Σ|GEX ayer| ;  NEW_PUT = −Σ ΔG_new puts / Σ|GEX ayer| (≥ 0 si entran puts)
  MECH     = Σ ΔG_mech / Σ|GEX ayer| ;  RAW = ΔGEX total / Σ|GEX ayer|
Prueba: correlación de rango diaria con el exceso a 5 y 20 sesiones (entrada en la apertura siguiente, referencia de igual
volatilidad y tamaño), descubrimiento hasta el 25/09 y confirmación desde el 28/09. Se fija antes de mirar: se esperaba que
NEW_* informe más que RAW y MECH; no se fija el signo (las calls nuevas pueden ser compras o ventas)."""
import sys, sqlite3
import numpy as np, pandas as pd
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
k = pd.read_sql("select * from k", sqlite3.connect("/home/claude/izz/gexres.sqlite"))
for c in ("spot", "strike", "cg", "pg", "co", "po"): k[c] = pd.to_numeric(k[c], errors="coerce")
k = k.drop_duplicates(["ticker", "day", "strike"])
days = sorted(k.day.unique()); nxt = {d: days[i + 1] for i, d in enumerate(days[:-1])}
prev = k[["ticker", "day", "strike", "cg", "pg", "co", "po"]].copy(); prev["day"] = prev.day.map(nxt)
mm = k.merge(prev.dropna(subset=["day"]), on=["ticker", "day", "strike"], suffixes=("", "0"))
for side, G, O_ in (("c", "cg", "co"), ("p", "pg", "po")):
    u1 = mm[G] / mm[O_].where(mm[O_] > 0); u0 = mm[G + "0"] / mm[O_ + "0"].where(mm[O_ + "0"] > 0)
    mm[f"new_{side}"] = (u1 * (mm[O_] - mm[O_ + "0"])).fillna(0)
    mm[f"mech_{side}"] = ((u1 - u0) * mm[O_ + "0"]).fillna(0)
mm["absg0"] = mm.cg0.abs() + mm.pg0.abs()
mm["near"] = (mm.strike / mm.spot - 1).abs() <= 0.05
agg = mm.groupby(["ticker", "day"]).agg(new_c=("new_c", "sum"), new_p=("new_p", "sum"), mech_c=("mech_c", "sum"),
                                         mech_p=("mech_p", "sum"), absg0=("absg0", "sum"),
                                         raw=("cg", "sum"), raw0=("cg0", "sum"), praw=("pg", "sum"), praw0=("pg0", "sum")).reset_index()
nr = mm[mm.near].groupby(["ticker", "day"]).agg(new_c_near=("new_c", "sum"), new_p_near=("new_p", "sum")).reset_index()
agg = agg.merge(nr, on=["ticker", "day"], how="left")
den = agg.absg0.where(agg.absg0 > 0)
agg["NEW_NET"] = (agg.new_c + agg.new_p) / den
agg["NEW_CALL"] = agg.new_c / den
agg["NEW_PUT"] = -agg.new_p / den
agg["NEW_NET_NEAR"] = (agg.new_c_near.fillna(0) + agg.new_p_near.fillna(0)) / den
agg["MECH"] = (agg.mech_c + agg.mech_p) / den
agg["RAW"] = ((agg.raw + agg.praw) - (agg.raw0 + agg.praw0)) / den
print(f"valor-días con día anterior: {len(agg):,}, días {agg.day.nunique()}; mediana |NEW_NET| {agg.NEW_NET.abs().median():.3f}, |MECH| {agg.MECH.abs().median():.3f}")
print(f"peso del OI nuevo en el cambio total (mediana de |new| / (|new| + |mech|)): "
      f"{(agg[['new_c','new_p']].sum(axis=1).abs() / (agg[['new_c','new_p']].sum(axis=1).abs() + agg[['mech_c','mech_p']].sum(axis=1).abs())).median():.0%}")
for h in (5, 20):
    r, refm = fwd(h, "open")
    rr = np.array([r.at[d, t] if (d in r.index and t in r.columns) else np.nan for d, t in zip(agg.day, agg.ticker)])
    kk = np.array([key.at[d, t] if (d in key.index and t in key.columns) else np.nan for d, t in zip(agg.day, agg.ticker)])
    ref = np.array([refm.at[d, q] if (d in refm.index and np.isfinite(q) and q in refm.columns) else np.nan for d, q in zip(agg.day, kk)])
    lq = np.array([bool(liq.at[d, t]) if (d in liq.index and t in liq.columns) else False for d, t in zip(agg.day, agg.ticker)])
    agg[f"x{h}"] = np.where(lq, rr - ref, np.nan)
def ic(df, col, h):
    v = df.dropna(subset=[col, f"x{h}"]).groupby("day").apply(lambda g: g[col].rank().corr(g[f"x{h}"].rank()) if len(g) >= 40 else np.nan)
    return pd.to_numeric(v, errors="coerce").dropna()
D1, D2 = agg.day <= "2026-09-25", agg.day >= "2026-09-28"
for col in ("NEW_NET", "NEW_CALL", "NEW_PUT", "NEW_NET_NEAR", "MECH", "RAW"):
    out = [f"{col:<13}"]
    for h in (5, 20):
        a, b = ic(agg[D1], col, h), ic(agg[D2], col, h)
        s = agg.dropna(subset=[col, f"x{h}"]).copy()
        s["q"] = s.groupby("day")[col].transform(lambda x: pd.qcut(x.rank(method="first"), 5, labels=False) if len(x) >= 40 else np.nan)
        sp = lambda m: (s[m & (s.q == 4)][f"x{h}"].mean() - s[m & (s.q == 0)][f"x{h}"].mean()) * 100
        out.append(f"{h}d IC {a.mean():+.3f} (t {T.nw_t(a.values, 1 if h == 5 else 4):+.1f}) → {b.mean():+.3f} | Q5−Q1 {sp(s.day <= '2026-09-25'):+.2f}/{sp(s.day >= '2026-09-28'):+.2f}%")
    print("  ".join(out))
agg.to_csv("research/gex_residual_20261203/panel.csv", index=False)
