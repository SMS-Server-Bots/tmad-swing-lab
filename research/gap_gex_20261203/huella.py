"""H6: ¿los movimientos grandes llevan «huella previa» de OI nuevo en su dirección?
Huella para el día d: evento OI_NUEVO (≥ 500 contratos y ≥ 10 % del OI del lado, strike ≥ 2 % OTM) con OI publicado la
mañana de d o de d−1 (= abierto en d−1 o d−2, antes del movimiento). CALL para subidas, PUT para bajadas.
Se compara con la frecuencia de huella en un valor-día cualquiera."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from swing_lab import history as H, oi_track as O

X = pd.read_pickle("/tmp/gapX.pkl")
E, _ = O.events(H.load_oi("/home/claude/hc"))
oid = sorted(E.day.unique()); X = X[X.day.isin(oid) | X.pday.isin(oid)]
days = sorted(set(X.day) | set(E.day)); prev = {d: days[i - 1] for i, d in enumerate(days) if i}
ev = {(r.ticker, r.day, r.side) for r in E.itertuples()}
def mark(t, d, side): return (t, d, side) in ev or (t, prev.get(d), side) in ev
X["fp_up"] = [mark(t, d, "CALL") for t, d in zip(X.ticker, X.day)]
X["fp_dn"] = [mark(t, d, "PUT") for t, d in zip(X.ticker, X.day)]
print(f"valor-días con datos de OI: {len(X):,}; huella CALL {X.fp_up.mean():.1%}, huella PUT {X.fp_dn.mean():.1%} (base)")
for k in (2, 3, 4):
    up, dn = X[X.day_ret >= k], X[X.day_ret <= -k]
    gu, gd = X[(X.gap >= k)], X[(X.gap <= -k)]
    print(f"\nMovimientos ≥ {k}σ:  subidas n={len(up)} con huella CALL {up.fp_up.mean():.1%} (×{up.fp_up.mean()/X.fp_up.mean():.1f})"
          f" | bajadas n={len(dn)} con huella PUT {dn.fp_dn.mean():.1%} (×{dn.fp_dn.mean()/X.fp_dn.mean():.1f})")
    print(f"   solo huecos ≥ {k}σ: al alza n={len(gu)} huella CALL {gu.fp_up.mean():.1%} | a la baja n={len(gd)} huella PUT {gd.fp_dn.mean():.1%}")
    # control: huella en la dirección contraria (¿es solo actividad general?)
    print(f"   huella contraria: subidas con PUT {up.fp_dn.mean():.1%} | bajadas con CALL {dn.fp_up.mean():.1%}")
# y al revés: de los valores con huella, ¿cuántos tienen movimiento grande en 1–2 días?
X = X.sort_values(["ticker", "day"]); g = X.groupby("ticker").day_ret
X["max_up2"] = pd.concat([X.day_ret, g.shift(-1)], axis=1).max(axis=1)
X["max_dn2"] = pd.concat([X.day_ret, g.shift(-1)], axis=1).min(axis=1)
for k in (2, 3):
    print(f"\nCon huella CALL: subida ≥ {k}σ en ese día o el siguiente {(X[X.fp_up].max_up2 >= k).mean():.1%} (base {(X.max_up2 >= k).mean():.1%})"
          f" | con huella PUT: bajada ≥ {k}σ {(X[X.fp_dn].max_dn2 <= -k).mean():.1%} (base {(X.max_dn2 <= -k).mean():.1%})")
