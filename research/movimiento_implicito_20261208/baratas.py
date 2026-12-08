"""¿Cuándo se mueve un valor MÁS de lo que descuenta su IV? (sin resultados) 08/12/2026.
Para cada valor y sesión S (06/11–25/11): IV ATM a ~30 días (vencimiento entre 20 y 45 días; media call/put en los 2 strikes
más cercanos) e IV del vencimiento más corto (≤ 10 días). Movimiento posterior = volatilidad realizada de los 5 días siguientes
(anualizada). Cociente = realizada / IV 30 d. Se quitan los valores con resultados entre S y S+6.
Candidatas (definidas antes de mirar): RV20 pasada / IV; pendiente (IV corta / IV 30 d); nivel de IV; inclinación de gamma
(GEX por strike, primera pasada de S); OI de calls − puts (cambio diario del mapa de calor). Correlación de rango por sesión."""
import sqlite3, glob, zlib, json, sys
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from swing_lab.gex_strike_track import nw_t
m = pd.read_pickle("/home/claude/data/massive/all.pkl")[["date", "ticker", "c"]]
ex = pd.concat(pd.read_csv(f, usecols=["date", "ticker", "c"]) for f in glob.glob("/tmp/labtest2/massive/grouped_daily_2026-1[12].csv.gz"))
m = pd.concat([m, ex]).drop_duplicates(["date", "ticker"], keep="last")
Cl = m.pivot(index="date", columns="ticker", values="c").sort_index()
lr = np.log(Cl).diff(); cal = list(Cl.index); pos = {d: i for i, d in enumerate(cal)}
rv20 = lr.rolling(20).std() * np.sqrt(252)
earn = pd.read_csv("research/resultados_opciones_20261207/eventos.csv")[["ticker", "R"]]
E2 = pd.read_csv("/home/claude/sec_data/edgar_filings.csv.gz", dtype=str)
E2 = E2[(E2.form == "8-K") & E2["items"].fillna("").str.contains("2.02", regex=False)][["ticker", "filing_date"]]
ed = E2.groupby("ticker").filing_date.apply(lambda s: sorted(s)).to_dict()
rows = []
for fpath in sorted(glob.glob("/home/claude/flowdata/2026-W*/flow_*.sqlite")):
    con = sqlite3.connect(fpath)
    cur = con.execute("select ticker, side, session_date, contracts_blob, oi_change_total from option_heatmap_snapshots where session_date >= '2026-11-06'")
    for t, side, sd, blob, oic in cur:
        rows.append((t, side, sd, blob, oic))
print("fotos:", len(rows))
snap = {}
for t, side, sd, blob, oic in rows:
    snap[(t, sd, side)] = (blob, oic)
recs = []
for (t, sd, side) in list(snap.keys()):
    if side != "call" or (t, sd, "put") not in snap or t not in Cl.columns or sd not in pos or pos[sd] + 5 >= len(cal): continue
    spot = Cl.at[sd, t]
    if not np.isfinite(spot) or spot < 3: continue
    ivs = {}
    for sd_ in ("call", "put"):
        d = pd.DataFrame(json.loads(zlib.decompress(snap[(t, sd, sd_)][0])))
        d = d[d.impliedVolatility > 0]
        for lab, lo, hi in (("iv30", 20, 45), ("ivc", 0, 10)):
            x = d[(d.dte >= lo) & (d.dte <= hi)]
            if not len(x): continue
            dte = x.dte.iloc[(x.dte - (30 if lab == "iv30" else 0)).abs().argmin()]
            x = x[x.dte == dte]; x = x.iloc[(x.strike - spot).abs().argsort()[:2]]
            ivs.setdefault(lab, []).append(x.impliedVolatility.mean())
    if len(ivs.get("iv30", [])) < 2: continue
    iv30 = np.mean(ivs["iv30"]); ivc = np.mean(ivs["ivc"]) if len(ivs.get("ivc", [])) == 2 else np.nan
    if iv30 > 5: iv30, ivc = iv30 / 100, ivc / 100
    if iv30 < 0.1: continue
    # sin resultados en la ventana
    fds = ed.get(t, [])
    if any(sd <= f_ <= cal[min(pos[sd] + 6, len(cal) - 1)] for f_ in fds): continue
    i = pos[sd]
    rv5 = lr.iloc[i + 1:i + 6, lr.columns.get_loc(t)].std() * np.sqrt(252)
    recs.append(dict(ticker=t, S=sd, iv30=iv30, ivc=ivc, rv5=rv5, rv20=rv20.at[sd, t],
                     oic_call=snap[(t, sd, "call")][1], oic_put=snap[(t, sd, "put")][1]))
X = pd.DataFrame(recs).dropna(subset=["rv5", "rv20"])
X["ratio"] = X.rv5 / X.iv30
X["vrp"] = X.rv20 / X.iv30; X["pend"] = X.ivc / X.iv30
X["oi_cp"] = pd.to_numeric(X.oic_call, errors="coerce") - pd.to_numeric(X.oic_put, errors="coerce")
g = pd.read_sql("select ticker, day S, sum(cg + pg) / sum(abs(cg) + abs(pg)) tilt from k where day >= '2026-11-06' group by ticker, day",
                sqlite3.connect("/home/claude/izz/gexres.sqlite"))
X = X.merge(g, on=["ticker", "S"], how="left")
X.to_csv("research/movimiento_implicito_20261208/baratas.csv", index=False)
print(f"valor-sesiones: {len(X)} ({X.S.nunique()} sesiones, {X.ticker.nunique()} valores)")
print(f"realizada 5 d / IV 30 d: mediana {X.ratio.median():.2f} | se mueve más de lo implícito el {np.mean(X.ratio > 1)*100:.0f} %")
print("\nCorrelación de rango por sesión con (realizada/IV) — media, t entre sesiones; y cociente mediano del quintil alto vs bajo")
for c in ("vrp", "pend", "iv30", "tilt", "oi_cp", "rv20"):
    ics = X.dropna(subset=[c]).groupby("S").apply(lambda d: d[c].rank().corr(d.ratio.rank()) if len(d) > 30 else np.nan).dropna()
    d = X.dropna(subset=[c]).copy(); d["q"] = d.groupby("S")[c].transform(lambda s: np.floor(s.rank(pct=True).mul(5).clip(upper=4.999)) if len(s) > 30 else np.nan)
    hi, lo = d[d.q == 4].ratio.median(), d[d.q == 0].ratio.median()
    print(f"{c:<8} n {int(X[c].notna().sum()):>5} | IC medio {ics.mean():+.3f} (t {nw_t(ics.values, 4):+.1f}; {len(ics)} sesiones) | quintil alto {hi:.2f} vs bajo {lo:.2f}")
