"""OI nuevo concentrado en un strike OTM (dinero que se posiciona de verdad) y si el valor «se mueve» después.

Datos: 1ª pasada GEX de cada día (OI por strike, sumado en todos los vencimientos), 92 sesiones 22/07–02/12.
El OI de la mañana del día t refleja la actividad del día t−1: se conoce en la 1ª pasada (~15:35 Madrid) → entrada a ese precio.
Evento CALL: strike ≥ 2 % por encima del precio con ΔOI de calls ≥ 500 contratos y ≥ 10 % del OI total de calls del valor.
Evento PUT: igual, strike ≥ 2 % por debajo, OI de puts.
«Se mueve a favor» (sin umbral fijo en %): el máximo a favor en los 20 cierres siguientes supera 1 desviación típica de
20 días del propio valor (σ diaria de los 20 días previos × √20). Pensado para calls/puts a ~3 meses: si se mueve se cobra;
si no, se cierra con poca pérdida.
"""
import sys, sqlite3
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from swing_lab import data as D, history as H

g = sqlite3.connect("/home/claude/izz/oi_all2.sqlite")
lv = pd.read_sql("select ticker, day, captured_at_utc, current_price, strike, call_oi, put_oi from lv", g)
for c in ("current_price", "strike", "call_oi", "put_oi"): lv[c] = pd.to_numeric(lv[c], errors="coerce")
days = sorted(lv.day.unique()); dprev = {d: days[i - 1] for i, d in enumerate(days) if i}
prev = lv.rename(columns={"call_oi": "c0", "put_oi": "p0", "current_price": "px0"}).drop(columns=[])
prev["day"] = prev.day.map({d: n for n, d in dprev.items()})
m = lv.merge(prev[["ticker", "day", "strike", "c0", "p0"]], on=["ticker", "day", "strike"], how="left")
m["dc"], m["dp"] = m.call_oi - m.c0, m.put_oi - m.p0
tot = m.groupby(["ticker", "day"]).agg(tc0=("c0", "sum"), tp0=("p0", "sum"), price=("current_price", "first"))
m = m.join(tot, on=["ticker", "day"])
m["otm"] = m.strike / m.price - 1

he, hi = H.load("/home/claude/hc")
eod = D.load_eod("/x", None, he); intra = D.load_intraday("/x", None, hi)
px = D.daily_prices(eod, intra)[["ticker", "date", "close"]].dropna()
cal = sorted(px.date.unique()); pos = {d: i for i, d in enumerate(cal)}
W = px.pivot(index="date", columns="ticker", values="close").reindex(cal)
lr = np.log(W).diff()
sig = lr.rolling(20, min_periods=10).std().shift(1)          # σ diaria con datos hasta el día anterior

def outcome(tk, day, entry, sgn, h=20):
    if day not in pos or tk not in W or pos[day] + h >= len(cal): return None
    i = pos[day]; path = W[tk].iloc[i:i + h + 1].values / entry - 1
    s = sig[tk].iloc[i] * np.sqrt(h)
    if not np.isfinite(s) or s <= 0 or not np.isfinite(path).all(): return None
    fav = np.max(sgn * path); adv = np.max(-sgn * path); fin = sgn * path[-1]
    k = int(np.argmax(sgn * path))
    return dict(mfe_s=fav / s, mae_s=adv / s, fin_s=fin / s, moved=fav >= s, sig20=s, t_mfe=k)

def events(side):
    dcol, base, mask = ("dc", "tc0", m.otm >= 0.02) if side == "CALL" else ("dp", "tp0", m.otm <= -0.02)
    e = m[mask & (m[dcol] >= 500) & (m[dcol] >= 0.10 * m[base]) & (m.price >= 3)].copy()
    e["new_share"] = e[dcol] / e[base]
    return e.sort_values("new_share").groupby(["ticker", "day"]).tail(1)

if __name__ == "__main__":
    rows = []
    for side, sgn in (("CALL", 1), ("PUT", -1)):
        for r in events(side).itertuples():
            o = outcome(r.ticker, r.day, r.price, sgn)
            if o: rows.append(dict(side=side, ticker=r.ticker, day=r.day, strike=r.strike, otm=r.otm,
                                   new_oi=r.dc if side == "CALL" else r.dp, new_share=r.new_share, **o))
    E = pd.DataFrame(rows)
    # Base: todos los valores y días, misma medida, en las dos direcciones
    B = []
    for tk in W.columns:
        for d in cal[20:len(cal) - 20:3]:
            pr = W[tk].get(d)
            if not np.isfinite(pr) or pr < 3: continue
            for side, sgn in (("CALL", 1), ("PUT", -1)):
                o = outcome(tk, d, pr, sgn)
                if o: B.append(dict(side=side, day=d, **o))
    B = pd.DataFrame(B)
    E.to_csv("research/oi_nuevo_20261203/eventos.csv", index=False); B.to_csv("research/oi_nuevo_20261203/base.csv", index=False)
    for side in ("CALL", "PUT"):
        e, b = E[E.side == side], B[B.side == side]
        print(f"{side}: {len(e)} eventos en {e.day.nunique()} días | se mueve a favor {e.moved.mean():.0%} (base {b.moved.mean():.0%}) | "
              f"máx. a favor {e.mfe_s.median():.2f}σ (base {b.mfe_s.median():.2f}) | máx. en contra {e.mae_s.median():.2f}σ "
              f"(base {b.mae_s.median():.2f}) | final {e.fin_s.median():+.2f}σ (base {b.fin_s.median():+.2f})")
