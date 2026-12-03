"""Entre los eventos de OI nuevo, ¿qué distingue a los que se mueven? Variables pensadas de antemano (no búsqueda):
racha (OI subiendo ya el día anterior), tamaño, distancia OTM, vencimiento del OI nuevo (> 60 días), tendencia previa,
y la idea de Raul: a los 3 días el precio fue en contra pero el OI del strike se mantuvo o creció («alguien lo sostiene»).
Base de comparación: todos los valores y días con la misma medida (≈ 22 % calls, 37 % puts en este periodo)."""
import sys, importlib.util
import numpy as np, pandas as pd
sys.path.insert(0, ".")
spec = importlib.util.spec_from_file_location("oe", "research/oi_nuevo_20261203/oi_eventos.py")
oe = importlib.util.module_from_spec(spec); sys.argv = ["x"]; spec.loader.exec_module(oe)
m, W, cal, pos, days = oe.m, oe.W, oe.cal, oe.pos, oe.days
ex = pd.read_sql("select ticker, day, expiration_date, dte, call_oi, put_oi from ex", oe.g)
for c in ("dte", "call_oi", "put_oi"): ex[c] = pd.to_numeric(ex[c], errors="coerce")
exp = ex.rename(columns={"call_oi": "c0", "put_oi": "p0"}); exp["day"] = exp.day.map({d: n for n, d in oe.dprev.items()})
ex = ex.merge(exp[["ticker", "day", "expiration_date", "c0", "p0"]], on=["ticker", "day", "expiration_date"], how="left")
ex["dc"], ex["dp"] = ex.call_oi - ex.c0, ex.put_oi - ex.p0
OI = m.set_index(["ticker", "day", "strike"])[["call_oi", "put_oi", "dc", "dp"]]
dpos = {d: i for i, d in enumerate(days)}

rows = []
for side, sgn, oc, dcol in (("CALL", 1, "call_oi", "dc"), ("PUT", -1, "put_oi", "dp")):
    for r in oe.events(side).itertuples():
        o = oe.outcome(r.ticker, r.day, r.price, sgn)
        if not o: continue
        i = dpos[r.day]
        prevd = days[i - 1] if i else None
        streak = prevd is not None and OI[dcol].get((r.ticker, prevd, r.strike), 0) > 0
        e = ex[(ex.ticker == r.ticker) & (ex.day == r.day) & (ex[dcol] > 0)]
        long_share = e.loc[e.dte > 60, dcol].sum() / e[dcol].sum() if e[dcol].sum() > 0 else np.nan
        pi = pos.get(r.day)
        trend = W[r.ticker].iloc[pi] / W[r.ticker].iloc[pi - 20] - 1 if pi and pi >= 20 else np.nan
        # Idea de Raul, observable el día +3: precio en contra y OI del strike mantenido
        held = against = after = None
        if i + 3 < len(days) and pi is not None and pi + 3 < len(cal):
            d3 = days[i + 3]; oi3 = OI[oc].get((r.ticker, d3, r.strike), np.nan); oi0 = getattr(r, oc)
            p3 = W[r.ticker].iloc[pi + 3]
            if np.isfinite(oi3) and np.isfinite(p3):
                held, against = oi3 >= oi0, sgn * (p3 / r.price - 1) < 0
                a = oe.outcome(r.ticker, cal[pi + 3], p3, sgn, h=17)
                after = a["moved"] if a else None
        rows.append(dict(side=side, day=r.day, ticker=r.ticker, moved=o["moved"], fin=o["fin_s"], streak=streak,
                         new_share=r.new_share, otm=abs(r.otm), long_share=long_share, trend=sgn * trend,
                         held=held, against=against, after=after))
E = pd.DataFrame(rows); E.to_csv("research/oi_nuevo_20261203/por_que_eventos.csv", index=False)

def split(e, col, label, q=None):
    x = e.dropna(subset=[col])
    if q is not None:
        cut = x[col].median(); a, b = x[x[col] > cut], x[x[col] <= cut]; la, lb = f"> mediana ({cut:.2f})", "≤ mediana"
    else:
        a, b = x[x[col] == True], x[x[col] == False]; la, lb = "sí", "no"
    print(f"   {label:<38} {la}: {a.moved.mean():.0%} (n {len(a)})   {lb}: {b.moved.mean():.0%} (n {len(b)})")

for side in ("CALL", "PUT"):
    e = E[E.side == side]
    print(f"\n{side}: {len(e)} eventos, se mueven a favor {e.moved.mean():.0%}")
    split(e, "streak", "OI ya subía el día anterior (racha)")
    split(e, "new_share", "tamaño del OI nuevo", q=1)
    split(e, "otm", "distancia OTM", q=1)
    split(e, "long_share", "parte del OI nuevo a > 60 días", q=1)
    split(e, "trend", "tendencia 20 días a favor", q=1)
    h = e.dropna(subset=["after"]).copy()
    for c in ("held", "against", "after"): h[c] = h[c].astype(str).eq("True")
    for lab, msk in (("precio en contra y OI mantenido", h.held & h.against), ("precio en contra y OI bajó", ~h.held & h.against),
                     ("precio a favor y OI mantenido", h.held & ~h.against)):
        print(f"   Día +3, {lab:<32} → se mueve en los 17 días siguientes: {h[msk].after.mean():.0%} (n {msk.sum()})")
    print(f"   Día +3, todos                            → {h.after.mean():.0%} (n {len(h)})")
