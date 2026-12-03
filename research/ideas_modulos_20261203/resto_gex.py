"""Lo que quedaba de la lógica del módulo GEX (gex_intelligence / perfil), con los campos que guarda el bot (4 meses).
Eventos fijados antes de mirar; entrada en la apertura siguiente; referencia de igual volatilidad y tamaño.
G1 cambio de signo del GEX cercano/semanal/corto (front/week/short_sign_flip) → (sin dirección prevista: se mira el signo)
G2 cambia el strike dominante (dominant_strike_changed) → idem
G3 cambio material de perfil con sesgo alcista / bajista (profile_bias) → a favor del sesgo
G4 flow_direction +1 (flujo alcista) / −1 (bajista) → a favor
Descubrimiento hasta 25/09, confirmación desde 28/09."""
import sys, sqlite3
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
o = pd.read_sql("select * from obs", sqlite3.connect("/home/claude/izz/adaptive/modulos.sqlite"))
o["is_canonical_daily_close"] = pd.to_numeric(o.is_canonical_daily_close, errors="coerce").fillna(0)
o = o.sort_values(["is_canonical_daily_close", "observed_at_utc"]).groupby(["snapshot_date", "ticker"]).tail(1)
def M(col, f=lambda s: s):
    return f(o.pivot_table(index="snapshot_date", columns="ticker", values=col, aggfunc="last")).reindex(index=C.index, columns=C.columns)
num = lambda s: s.apply(pd.to_numeric, errors="coerce")
fl = {c: M(c, num) for c in ("front_sign_flip", "week_sign_flip", "short_sign_flip", "dominant_strike_changed", "profile_material_change", "flow_direction")}
pb = o.pivot(index="snapshot_date", columns="ticker", values="profile_bias") if "profile_bias" in o else None
pb = o.drop_duplicates(["snapshot_date", "ticker"]).pivot(index="snapshot_date", columns="ticker", values="profile_bias").reindex(index=C.index, columns=C.columns)
D1 = pd.DataFrame(np.broadcast_to((C.index <= "2026-09-25")[:, None], C.shape), index=C.index, columns=C.columns)
D2 = pd.DataFrame(np.broadcast_to((C.index >= "2026-09-28")[:, None], C.shape), index=C.index, columns=C.columns)
print("valores de profile_bias:", pd.Series(pb.values.ravel()).dropna().value_counts().head(8).to_dict())
def both(lab, cond, s):
    for wl, wm in (("desc", D1), ("conf", D2)):
        study(f"{lab} [{wl}]", cond & liq & wm, s)
for c in ("front_sign_flip", "week_sign_flip", "short_sign_flip", "dominant_strike_changed", "profile_material_change"):
    both(f"G {c} = 1", fl[c] == 1, 1)
low = pb.astype(str).apply(lambda s: s.str.lower())
both("G3 perfil con sesgo alcista", (fl["profile_material_change"] == 1) & low.apply(lambda s: s.str.contains("call|bull|up|positive")), 1)
both("G3 perfil con sesgo bajista", (fl["profile_material_change"] == 1) & low.apply(lambda s: s.str.contains("put|bear|down|negative")), -1)
both("G4 flow_direction +1", fl["flow_direction"] >= 1, 1)
both("G4 flow_direction −1", fl["flow_direction"] <= -1, -1)
