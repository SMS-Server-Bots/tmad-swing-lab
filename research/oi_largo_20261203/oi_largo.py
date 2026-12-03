"""OI nuevo en opciones LARGAS (57+ días, el cubo «long» del GEX de tmad.app) — lo más cercano a quien se posiciona a ~3 meses.
Fuente: payload GEX guardado en raw_intraday (OI por strike y plazo: 0–7, 8–56, 57+ días), 1ª foto de cada valor y día.
Evento (fijado antes de mirar): strike ≥ 2 % OTM con ≥ 300 contratos LARGOS nuevos y ≥ 10 % del OI largo del lado.
Comparación: igual con el cubo 8–56 días. Resultado: «se mueve a favor» ≥ 1σ del propio valor en 20 y en 40 cierres."""
import sys, sqlite3
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from swing_lab import data as D, history as H, top10 as T

hz = pd.read_sql("select * from hz", sqlite3.connect("/home/claude/izz/hz.sqlite"))
for c in ("spot", "strike", "n_c", "n_p", "s_c", "s_p", "l_c", "l_p"): hz[c] = pd.to_numeric(hz[c], errors="coerce")
hz = hz.drop_duplicates(["ticker", "day", "strike"])
days = sorted(hz.day.unique()); nxt = {d: days[i + 1] for i, d in enumerate(days[:-1])}
pv = hz[["ticker", "day", "strike", "s_c", "s_p", "l_c", "l_p"]].copy(); pv["day"] = pv.day.map(nxt)
m = hz.merge(pv.dropna(subset=["day"]), on=["ticker", "day", "strike"], suffixes=("", "0"))
tk_days = m.groupby("day").ticker.nunique()
print(f"valor-días con día anterior: {m.groupby(['ticker','day']).ngroups:,}; valores por día (mediana) {tk_days.median():.0f}")
tot = m.groupby(["ticker", "day"])[["s_c0", "s_p0", "l_c0", "l_p0"]].sum().add_prefix("t_")
m = m.join(tot, on=["ticker", "day"]); m["otm"] = m.strike / m.spot - 1

he, hi = H.load("/home/claude/hc")
px = D.daily_prices(D.load_eod("/x", None, he), D.load_intraday("/x", None, hi))[["ticker", "date", "close"]].dropna()
cal = sorted(px.date.unique()); pos = {d: i for i, d in enumerate(cal)}
W = px.pivot(index="date", columns="ticker", values="close").reindex(cal)
sig = np.log(W).diff().rolling(20, min_periods=10).std().shift(1)

def moved(tk, d, entry, sgn, h):
    i = pos.get(d)
    if i is None or tk not in W or i + h >= len(cal): return np.nan
    path = W[tk].iloc[i:i + h + 1].values / entry - 1; s = sig[tk].iloc[i] * np.sqrt(h)
    if not np.isfinite(s) or s <= 0 or not np.isfinite(path).all(): return np.nan
    return float(np.max(sgn * path) >= s)

def base(h, side_sgn, sample_days):
    out = []
    for d in sample_days:
        i = pos.get(d)
        if i is None or i + h >= len(cal): continue
        path = W.iloc[i:i + h + 1] / W.iloc[i] - 1; s = sig.iloc[i] * np.sqrt(h)
        ok = (W.iloc[i] >= 3) & s.gt(0) & path.notna().all()
        out.append(((side_sgn * path).max()[ok] >= s[ok]).mean())
    return np.nanmean(out)

for bucket, lab, mn in (("l", "LARGO 57+ días", 300), ("s", "MEDIO 8–56 días", 300)):
    for side, sgn, mask in (("CALL", 1, m.otm >= 0.02), ("PUT", -1, m.otm <= -0.02)):
        c, c0, t0 = f"{bucket}_{side[0].lower()}", f"{bucket}_{side[0].lower()}0", f"t_{bucket}_{side[0].lower()}0"
        e = m[mask].copy(); e["new"] = e[c] - e[c0]
        e = e[(e.new >= mn) & (e.new >= 0.10 * e[t0]) & (e.spot >= 3)]
        e = e.sort_values("new").groupby(["ticker", "day"]).tail(1)
        r = {}
        for h in (20, 40):
            mv = np.array([moved(t, d, p, sgn, h) for t, d, p in zip(e.ticker, e.day, e.spot)])
            ok = ~np.isnan(mv); r[h] = (mv[ok].mean() if ok.any() else np.nan, ok.sum(),
                                        base(h, sgn, sorted(e.day[ok].unique())))
        print(f"{lab:<16} {side}: {len(e):>4} eventos | 20 cierres: se mueve {r[20][0]:.0%} (n {r[20][1]}, base {r[20][2]:.0%})"
              f" | 40 cierres: {r[40][0]:.0%} (n {r[40][1]}, base {r[40][2]:.0%})")

# Control de liquidez: base solo con los valores que tienen payload GEX ese día (los ~270 más líquidos), y con los de
# OI total del lado en el tercio alto (los eventos exigen ≥ 300 contratos: sesgo hacia valores grandes).
print("\nControl: base restringida a valores comparables")
def base_set(h, sgn, d, tks):
    i = pos.get(d)
    if i is None or i + h >= len(cal): return []
    tks = [t for t in tks if t in W]
    path = W[tks].iloc[i:i + h + 1] / W[tks].iloc[i] - 1; s = sig[tks].iloc[i] * np.sqrt(h)
    ok = (W[tks].iloc[i] >= 3) & s.gt(0) & path.notna().all()
    return list(((sgn * path).max()[ok] >= s[ok]).astype(float))
tt = m.groupby(["ticker", "day"])[["t_l_p0", "t_s_p0", "t_l_c0", "t_s_c0"]].first().reset_index()
for bucket, lab, mn in (("l", "LARGO 57+", 300), ("s", "MEDIO 8–56", 300)):
    for side, sgn, mask in (("CALL", 1, m.otm >= 0.02), ("PUT", -1, m.otm <= -0.02)):
        c, c0, t0 = f"{bucket}_{side[0].lower()}", f"{bucket}_{side[0].lower()}0", f"t_{bucket}_{side[0].lower()}0"
        e = m[mask].copy(); e["new"] = e[c] - e[c0]
        e = e[(e.new >= mn) & (e.new >= 0.10 * e[t0]) & (e.spot >= 3)].sort_values("new").groupby(["ticker", "day"]).tail(1)
        mv = np.array([moved(t, d, p, sgn, 20) for t, d, p in zip(e.ticker, e.day, e.spot)]); ok = ~np.isnan(mv)
        b_all, b_big = [], []
        for d in sorted(e.day[ok].unique()):
            x = tt[tt.day == d]; b_all += base_set(20, sgn, d, list(x.ticker))
            b_big += base_set(20, sgn, d, list(x[x[t0] >= x[t0].quantile(2 / 3)].ticker))
        print(f"{lab:<11} {side}: eventos {mv[ok].mean():.0%} (n {ok.sum()}) | base líquidos {np.mean(b_all):.0%} | base tercio alto de OI {np.mean(b_big):.0%}")
