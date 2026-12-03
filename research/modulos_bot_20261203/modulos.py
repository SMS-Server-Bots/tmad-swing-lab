"""Calibración de los MÓDULOS del bot de alertas (03/12/2026): puntuaciones guardadas por el propio bot en
feature_observations (ZIP semanales tmad_adaptive_*), una por valor y día (la canónica de cierre si existe).
Módulos: mercado/sector, contagio de ETF relacionados y líderes (relationship_*), grafo, apalancados, fuerza relativa,
acumulación de calls/puts, tendencia del Scanner, estructura de GEX por plazos, etc.
Prueba: correlación de rango diaria de cada puntuación con el exceso a 5 y 20 sesiones (entrada en la apertura siguiente,
referencia de igual volatilidad y tamaño, Massive). Descubrimiento hasta el 25/09, confirmación desde el 28/09.
Lectura del bot: puntuación alta = alcista (salvo las de «deterioro»). Se marca ✔ si el signo esperado se cumple en las dos
ventanas con |t| ≥ 2 en descubrimiento."""
import sys, sqlite3
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *

o = pd.read_sql("select * from obs", sqlite3.connect("/home/claude/izz/adaptive/modulos.sqlite"))
o["is_canonical_daily_close"] = pd.to_numeric(o.is_canonical_daily_close, errors="coerce").fillna(0)
o = o.sort_values(["is_canonical_daily_close", "observed_at_utc"]).groupby(["snapshot_date", "ticker"]).tail(1)
print(f"observaciones: {len(o):,} valor-días, {o.snapshot_date.nunique()} días ({o.snapshot_date.min()} → {o.snapshot_date.max()}), "
      f"canónicas {o.is_canonical_daily_close.mean():.0%}")
SC = {  # puntuación: signo esperado (+1 alcista si sube)
    "sector_context_score": 1, "sector_breadth_score": 1, "sector_etf_score": 1, "leveraged_confirmation_score": 1,
    "relationship_context_score": 1, "relationship_lead_lag_score": 1, "graph_context_score": 1, "node_direction_score": 1,
    "relative_strength_vs_market": 1, "relative_strength_vs_sector": 1, "call_accumulation_score": 1,
    "put_accumulation_score": -1, "scanner_trend_score": 1, "momentum_score": 1, "rsi": 1,
    "relational_deterioration_score": -1, "relationship_deterioration_score": -1, "sector_deterioration_score": -1,
    "gamma_flip_distance_pct": 1, "price_vs_vwap_pct": 1, "gex_term_near_minus_swing": 1, "long_gross_share_pct": 1,
    "near_gross_share_pct": 1, "long_gex_change_pct": 1, "near_gex_change_pct": 1, "swing_gex_change_pct": 1,
    "total_gex_change_pct": 1, "pc_ratio": -1, "put_wall_pct": 1, "call_wall_pct": 1,
}
for c in SC: o[c] = pd.to_numeric(o[c], errors="coerce")
o = o[o.snapshot_date.isin(set(C.index))]
for h in (5, 20):
    r, refm = fwd(h, "open")
    rr = np.array([r.at[d, t] if t in r.columns else np.nan for d, t in zip(o.snapshot_date, o.ticker)])
    kk = np.array([key.at[d, t] if t in key.columns else np.nan for d, t in zip(o.snapshot_date, o.ticker)])
    ok = np.array([bool(liq.at[d, t]) if t in liq.columns else False for d, t in zip(o.snapshot_date, o.ticker)])
    ref = np.array([refm.at[d, k] if (d in refm.index and np.isfinite(k) and k in refm.columns) else np.nan for d, k in zip(o.snapshot_date, kk)])
    o[f"x{h}"] = np.where(ok, rr - ref, np.nan)
DISC, CONF = o.snapshot_date <= "2026-09-25", o.snapshot_date >= "2026-09-28"
def ic(sub, col, h):
    s = sub.dropna(subset=[col, f"x{h}"])
    if s.empty: return np.nan, np.nan, 0
    v = s.groupby("snapshot_date").apply(lambda g: g[col].rank().corr(g[f"x{h}"].rank()) if len(g) >= 50 and g[col].nunique() > 5 else np.nan)
    v = pd.to_numeric(pd.Series(v).squeeze() if isinstance(v, pd.DataFrame) else v, errors="coerce").dropna() if len(v) else pd.Series(dtype=float)
    if len(v) == 0: return np.nan, np.nan, 0
    return v.mean(), T.nw_t(v.values, 1 if h == 5 else 4) if len(v) > 5 else np.nan, len(v)
def qspread(sub, col, h):
    s = sub.dropna(subset=[col, f"x{h}"]).copy()
    if s.empty: return np.nan
    s["q"] = s.groupby("snapshot_date")[col].transform(lambda x: pd.qcut(x.rank(method="first"), 5, labels=False) if x.nunique() > 5 else np.nan)
    return s[s.q == 4][f"x{h}"].mean() - s[s.q == 0][f"x{h}"].mean()
rows = []
for col, sg in SC.items():
    line = [f"{col:<34} cob {o[col].notna().mean():.0%}"]
    for h in (5, 20):
        a = ic(o[DISC], col, h); b = ic(o[CONF], col, h)
        sa, sb = sg * a[0], sg * b[0]
        mark = " ✔" if (np.isfinite(a[1]) and sg * a[1] >= 2 and sb > 0) else (" ✘" if (np.isfinite(a[1]) and sg * a[1] <= -2 and sb < 0) else "")
        line.append(f"{h}d IC {sa:+.3f} (t {sg*a[1]:+.1f}) → conf {sb:+.3f} | Q5−Q1 {sg*qspread(o[DISC], col, h)*100:+.2f}/{sg*qspread(o[CONF], col, h)*100:+.2f}%{mark}")
        rows.append(dict(modulo=col, h=h, ic_desc=sa, t_desc=sg * a[1], ic_conf=sb, t_conf=sg * b[1] if np.isfinite(b[1]) else np.nan))
    print("  ".join(line))
pd.DataFrame(rows).to_csv("research/modulos_bot_20261203/ic_modulos.csv", index=False)
print("\n(IC con el signo de la lectura del bot: + = el módulo acierta. ✔ = acierta en las dos ventanas; ✘ = falla en las dos)")
