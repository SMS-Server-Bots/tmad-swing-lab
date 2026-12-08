"""Movimiento implícito frente a real en resultados (universo TMAD, mapa de calor de opciones, nov–dic 2026). 08/12/2026.
Foto de la sesión ANTERIOR al día del anuncio (S). Implícito = 0,8 × IV ATM (media call/put en los 2 strikes más cercanos al
cierre de S) × √(días hasta el vencimiento/365), primer vencimiento que cubre la reacción (≤ 10 días). Real = |cierre R / cierre S − 1|.
Histórico = media de |reacción| (cierre previo → cierre del día de reacción) en los resultados oficiales anteriores (hasta 4)."""
import sqlite3, glob, zlib, json
import numpy as np, pandas as pd
# precios
m = pd.read_pickle("/home/claude/data/massive/all.pkl")[["date", "ticker", "c"]]
ex = pd.concat(pd.read_csv(f, usecols=["date", "ticker", "c"]) for f in glob.glob("/tmp/labtest2/massive/grouped_daily_2026-1[12].csv.gz"))
m = pd.concat([m, ex]).drop_duplicates(["date", "ticker"], keep="last")
Cl = m.pivot(index="date", columns="ticker", values="c").sort_index()
cal = list(Cl.index); pos = {d: i for i, d in enumerate(cal)}
# resultados oficiales
uni = set(r[0] for r in sqlite3.connect("/home/claude/hc/eod.sqlite").execute("select distinct ticker from snap"))
f = pd.read_csv("/home/claude/sec_data/edgar_filings.csv.gz", dtype=str)
e = f[(f.form == "8-K") & f["items"].fillna("").str.contains("2.02", regex=False) & f.ticker.isin(uni)].copy()
e["et"] = pd.to_datetime(e.acceptance, utc=True).dt.tz_convert("America/New_York")
e["A"] = e.et.dt.strftime("%Y-%m-%d"); e["after"] = (e.et.dt.hour * 60 + e.et.dt.minute) >= 16 * 60
e = e.sort_values("et").drop_duplicates(["ticker", "A"])
def nxt(d):
    i = np.searchsorted(cal, d, side="right"); return cal[i] if i < len(cal) else None
def react(t, A, after):
    if t not in Cl.columns: return None
    A2 = A if A in pos else nxt(A)
    if A2 is None: return None
    R = nxt(A2) if (after or A not in pos) else A2
    if R is None or pos[R] < 1: return None
    S = cal[pos[A2] - 1]; P = cal[pos[R] - 1]
    return S, R, Cl.at[R, t] / Cl.at[P, t] - 1, Cl.at[R, t] / Cl.at[S, t] - 1
rows = []
for r in e.itertuples():
    x = react(r.ticker, r.A, r.after)
    if x: rows.append(dict(ticker=r.ticker, A=r.A, after=r.after, S=x[0], R=x[1], reac=x[2], mov=x[3]))
E = pd.DataFrame(rows).dropna(subset=["reac"])
E = E.sort_values(["ticker", "R"])
E["hist"] = E.groupby("ticker").reac.transform(lambda s: s.abs().shift(1).rolling(4, min_periods=2).mean())
E["n_hist"] = E.groupby("ticker").reac.transform(lambda s: s.abs().shift(1).rolling(4, min_periods=1).count())
# foto de opciones de la sesión S
snaps = {}
for fpath in sorted(glob.glob("/home/claude/flowdata/2026-W*/flow_*.sqlite")):
    con = sqlite3.connect(fpath)
    for t, side, sd, blob in con.execute("select ticker, side, session_date, contracts_blob from option_heatmap_snapshots"):
        snaps[(t, side, sd)] = blob
print("fotos de opciones:", len(snaps), "| sesiones:", sorted({k[2] for k in snaps})[:3], "…", sorted({k[2] for k in snaps})[-3:])
def atm_iv(t, S, days):
    spot = Cl.at[S, t] if t in Cl.columns else np.nan
    out = {}
    for side in ("call", "put"):
        b = snaps.get((t, side, S))
        if b is None: return None
        d = pd.DataFrame(json.loads(zlib.decompress(b)))
        d = d[(d.dte >= days) & (d.dte <= 10) & (d.impliedVolatility > 0)]
        if not len(d): return None
        dte = d.dte.min(); d = d[d.dte == dte]
        d = d.iloc[(d.strike - spot).abs().argsort()[:2]]
        out[side] = (d.impliedVolatility.mean(), dte)
    iv = (out["call"][0] + out["put"][0]) / 2
    iv = iv / 100 if iv > 5 else iv
    return iv, out["call"][1]
rec = []
for r in E[(E.S >= "2026-10-16") & (E.S <= "2026-12-03")].itertuples():
    days = (pd.Timestamp(r.R) - pd.Timestamp(r.S)).days
    x = atm_iv(r.ticker, r.S, days)
    if x is None: continue
    iv, dte = x
    rec.append(dict(ticker=r.ticker, S=r.S, R=r.R, after=r.after, iv=iv, dte=dte, impl=0.8 * iv * np.sqrt(dte / 365),
                    real=abs(r.mov), reac=r.reac, hist=r.hist))
X = pd.DataFrame(rec)
X = X[X.iv >= 0.15].copy()   # IV absurda (p. ej. ENVX 0,056) = dato malo
X["ratio"] = X.real / X.impl
X.to_csv("research/movimiento_implicito_20261208/eventos.csv", index=False)
print(f"\nresultados con foto de opciones: {len(X)} ({X.ticker.nunique()} valores), {X.S.min()} → {X.S.max()}")
print(f"movimiento implícito mediano {X.impl.median()*100:.1f} % | real mediano {X.real.median()*100:.1f} % | real/implícito: mediana {X.ratio.median():.2f}, media {X.ratio.mean():.2f}")
print(f"se mueve MÁS de lo implícito: {np.mean(X.ratio > 1)*100:.0f} % de las veces")
Y = X.dropna(subset=["hist"]).copy(); Y["hist_vs_impl"] = Y["hist"] / Y["impl"]
print(f"\ncon histórico de reacciones (≥ 2 anteriores): {len(Y)}")
Y["q"] = pd.qcut(Y.hist_vs_impl, 4, labels=["Q1 histórico ≪ implícito", "Q2", "Q3", "Q4 histórico ≫ implícito"])
print(Y.groupby("q", observed=True).agg(n=("ratio", "size"), hist_impl=("hist_vs_impl", "median"), real_impl_mediana=("ratio", "median"),
      mas_que_implicito=("ratio", lambda s: np.mean(s > 1) * 100)).round(2).to_string())
print("corr de rango (histórico/implícito) vs (real/implícito):", round(Y.hist_vs_impl.rank().corr(Y.ratio.rank()), 3))
