"""¿El posicionamiento en opciones antes de los resultados anticipa la reacción? (universo TMAD, jul–dic 2026; 07/12/2026)
Fechas oficiales: 8-K item 2.02 (SEC). Reacción R: si la presentación es ≥ 16:00 Nueva York → sesión siguiente; si no, ese día.
Datos previos (sin mirar el anuncio): escáner EOD del día ANTERIOR al anuncio (S); OI de la primera pasada GEX del día ANTERIOR
al anuncio frente a 5 sesiones antes (la primera versión usaba el día del anuncio y, en anuncios antes de la apertura, la foto ya
llevaba el precio posterior: correlación falsa de −0,5). Reacción = cierre R / cierre R−1 − 1 menos la mediana del
universo ese día, en σ de 60 días. Correlación de rango (Spearman) por temporada: T1 jul–sep, T2 oct–dic."""
import sqlite3, glob
import numpy as np, pandas as pd
# precios (Massive hasta el 04/12)
pm = pd.concat(pd.read_csv(f) for f in sorted(glob.glob("/tmp/labtest2/massive/grouped_daily_2026-0[3-9].csv.gz") +
                                                  glob.glob("/tmp/labtest2/massive/grouped_daily_2026-1[0-2].csv.gz")))
con = sqlite3.connect("/home/claude/hc/eod.sqlite")
uni = sorted(r[0] for r in con.execute("select distinct ticker from snap"))
pm = pm[pm.ticker.isin(uni)]
Cl = pm.pivot_table(index="date", columns="ticker", values="c").sort_index()
Op = pm.pivot_table(index="date", columns="ticker", values="o").sort_index()
cal = list(Cl.index); pos = {d: i for i, d in enumerate(cal)}
lr = np.log(Cl).diff(); sig = lr.rolling(60, min_periods=40).std().shift(1)
ret = Cl.pct_change(); mret = ret.median(axis=1)
# resultados oficiales
f = pd.read_csv("/home/claude/sec_data/edgar_filings.csv.gz", dtype=str)
e = f[(f.form == "8-K") & f["items"].fillna("").str.contains("2.02", regex=False) & f.ticker.isin(uni)].copy()
e["et"] = pd.to_datetime(e.acceptance, utc=True).dt.tz_convert("America/New_York")
e["A"] = e.et.dt.strftime("%Y-%m-%d"); e["after"] = e.et.dt.hour * 60 + e.et.dt.minute >= 16 * 60
e = e[(e.A >= "2026-07-29") & (e.A <= "2026-11-27")].drop_duplicates(["ticker", "A"])
def nxt(d, k=1):
    i = np.searchsorted(cal, d, side="right" if k > 0 else "left")
    j = i + k - 1 if k > 0 else i + k
    return cal[j] if 0 <= j < len(cal) else None
rows = []
for r in e.itertuples():
    if r.ticker not in Cl.columns: continue
    A = r.A if r.A in pos else nxt(r.A)          # si el anuncio cae en festivo/fin de semana
    if A is None: continue
    R = nxt(A) if (r.after or r.A not in pos) else A
    if R is None or pos[R] < 1: continue
    p0 = cal[pos[R] - 1]
    s = sig.at[R, r.ticker]
    if not np.isfinite(s) or s <= 0: continue
    re = ret.at[R, r.ticker] - mret.at[R]
    S = cal[pos[A] - 1] if pos[A] >= 1 else None
    d5 = (Cl.at[cal[pos[R] + 5], r.ticker] / Cl.at[R, r.ticker] - 1 - (Cl.loc[cal[pos[R] + 5]] / Cl.loc[R] - 1).median()) if pos[R] + 5 < len(cal) else np.nan
    d20 = (Cl.at[cal[pos[R] + 20], r.ticker] / Cl.at[R, r.ticker] - 1 - (Cl.loc[cal[pos[R] + 20]] / Cl.loc[R] - 1).median()) if pos[R] + 20 < len(cal) else np.nan
    rows.append(dict(ticker=r.ticker, A=A, R=R, S=S, after=r.after, reac=re, reac_z=re / s, d5=d5, d20=d20, px=Cl.at[p0, r.ticker]))
E = pd.DataFrame(rows).dropna(subset=["reac_z"])
print("resultados con reacción medible:", len(E), "| valores:", E.ticker.nunique(), "| |reacción| media", f"{E.reac_z.abs().mean():.2f}σ")
# escáner del día S
sc = pd.read_sql("select ticker, trade_date, otm_call_volume_z, otm_put_volume_z, pc_ratio, put_call_ratio, iv_z_spread, iv_change, "
                 "momentum_score, long_score, total_gex, gex_change, rvol from snap", con)
sc = sc.drop_duplicates(["ticker", "trade_date"], keep="last")
E = E.merge(sc, left_on=["ticker", "S"], right_on=["ticker", "trade_date"], how="left")
E["call_menos_put_z"] = pd.to_numeric(E.otm_call_volume_z, errors="coerce") - pd.to_numeric(E.otm_put_volume_z, errors="coerce")
# OI: primera pasada por día
o = sqlite3.connect("/home/claude/hc/oi.sqlite")
lv = pd.read_sql("select ticker, substr(captured_at_utc,1,10) d, current_price p, strike, call_oi, put_oi from lv", o)
for c in ("p", "strike", "call_oi", "put_oi"): lv[c] = pd.to_numeric(lv[c], errors="coerce")
lv["c_otm"] = lv.call_oi.where(lv.strike > lv.p, 0); lv["p_otm"] = lv.put_oi.where(lv.strike < lv.p, 0)
oi = lv.groupby(["ticker", "d"])[["call_oi", "put_oi", "c_otm", "p_otm"]].sum().reset_index()
oid = sorted(oi.d.unique()); opos = {d: i for i, d in enumerate(oid)}
oi = oi.set_index(["ticker", "d"])
def doi(t, A, col):
    if A not in opos or opos[A] < 5: return np.nan
    a, b = (t, A), (t, oid[opos[A] - 5])
    if a not in oi.index or b not in oi.index: return np.nan
    x0 = oi.at[b, col]
    return oi.at[a, col] / x0 - 1 if x0 > 0 else np.nan
for col in ("call_oi", "put_oi", "c_otm", "p_otm"):
    E[f"d_{col}"] = [doi(t, S, col) for t, S in zip(E.ticker, E.S)]   # día ANTERIOR al anuncio: sin precio posterior
E["d_call_menos_put"] = E.d_call_oi - E.d_put_oi
E["d_otm_call_menos_put"] = E.d_c_otm - E.d_p_otm
E["temporada"] = np.where(E.R < "2026-10-01", "T1 jul–sep", "T2 oct–dic")
E.to_csv("research/resultados_opciones_20261207/eventos.csv", index=False)
FEATS = ["otm_call_volume_z", "otm_put_volume_z", "call_menos_put_z", "pc_ratio", "put_call_ratio", "iv_z_spread", "iv_change",
         "momentum_score", "long_score", "gex_change", "rvol", "d_call_oi", "d_put_oi", "d_call_menos_put", "d_otm_call_menos_put"]
print("\nCorrelación de rango con la reacción (dirección) y con su tamaño (|reacción|), por temporada")
print(f"{'dato':<24} {'n':>5} | {'dir T1':>7} {'dir T2':>7} | {'tam T1':>7} {'tam T2':>7} | {'deriva20 T1':>11} {'T2':>6}")
for c in FEATS:
    x = pd.to_numeric(E[c], errors="coerce"); ok = x.notna()
    out = []
    for tgt in ("reac_z", "abs", "d20"):
        for t in ("T1 jul–sep", "T2 oct–dic"):
            m_ = ok & (E.temporada == t)
            y = E.reac_z.abs() if tgt == "abs" else E[tgt]
            mm = m_ & y.notna()
            out.append(x[mm].rank().corr(y[mm].rank()) if mm.sum() > 30 else np.nan)
    print(f"{c:<24} {int(ok.sum()):>5} | {out[0]:+7.3f} {out[1]:+7.3f} | {out[2]:+7.3f} {out[3]:+7.3f} | {out[4]:+11.3f} {out[5]:+6.3f}")
print("\n(con ~600–800 casos por temporada, |correlación| < 0,08 es ruido; buscar el mismo signo y > 0,08 en las dos)")
