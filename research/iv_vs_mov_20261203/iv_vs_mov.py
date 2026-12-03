"""¿Anticipa TMAD más movimiento del que cobran las opciones? (03/12/2026)

IV ATM por valor y día: mapa de calor diario (flow semanal W46–W48, 10–25/11), vencimiento de 5–45 días más próximo,
2 strikes más cercanos, media call/put (como en flow_20261124). También IV «3 meses» (vencimiento de 60–120 días).
Movimiento previsto: GBM entrenado SOLO con fechas anteriores (walk-forward, historia desde julio) que predice la
volatilidad realizada de los 5 cierres siguientes con las ~110 variables del Scanner. Alternativas simples: vol20 histórica.
P&L: straddle ATM a 30 días comprado al cierre con la IV del día y valorado 5 cierres después con la MISMA IV (aísla el
movimiento; sin costes). Lo relevante es el RELATIVO: decil alto de (previsto / IV) frente al resto del mismo día.
"""
import sys, json, zlib, math, sqlite3, glob
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
sys.path.insert(0, ".")
from swing_lab import data as D, history as H, top10 as T
from swing_lab.store import build, feature_columns

# ---- IV
FLOWS = ["/home/claude/data/w46/2026-W46/flow_2026-W46.sqlite", "/home/claude/data/w47/2026-W47/flow_2026-W47.sqlite",
         "/home/claude/data/w48b/2026-W48/flow_2026-W48.sqlite"]
iv = []
for f in FLOWS:
    for t, sd, spot, blob in sqlite3.connect(f).execute(
            "select ticker, session_date, spot, contracts_blob from option_heatmap_snapshots where session_date >= '2026-11-10'"):
        if not spot or not blob: continue
        try: x = pd.DataFrame(json.loads(zlib.decompress(blob)))
        except Exception: continue
        if x.empty or "impliedVolatility" not in x: continue
        x = x[x.impliedVolatility > 0.10]
        r = {"ticker": t, "date": sd}
        for lab, lo, hi in (("iv30", 5, 45), ("iv90", 60, 120)):
            y = x[(x.dte >= lo) & (x.dte <= hi)]
            if y.empty: continue
            e = y.dte.min(); y = y[y.dte == e].assign(dist=lambda z: (z.strike / spot - 1).abs()).nsmallest(2, "dist")
            if y.dist.min() < 0.05: r[lab] = y.impliedVolatility.mean()
        iv.append(r)
IV = pd.DataFrame(iv).groupby(["ticker", "date"]).mean(numeric_only=True).reset_index()
print(f"IV: {len(IV):,} valor-días, {IV.date.nunique()} sesiones ({IV.date.min()} → {IV.date.max()}); con iv90 {IV.iv90.notna().mean():.0%}")

# ---- precios, objetivo y modelo
he, hi = H.load("/home/claude/hc")
eod = D.load_eod("/x", None, he)
px = D.daily_prices(eod, D.load_intraday("/x", None, hi))[["ticker", "date", "close"]].dropna()
cal = sorted(px.date.unique()); pos = {d: i for i, d in enumerate(cal)}
W = px.pivot(index="date", columns="ticker", values="close").reindex(cal)
lr = np.log(W).diff()
rv5 = pd.DataFrame({cal[i]: (lr.iloc[i + 1:i + 6] ** 2).mean() ** 0.5 * math.sqrt(252) for i in range(len(cal) - 5)}).T
vol20 = lr.rolling(20, min_periods=10).std() * math.sqrt(252)
s = build(eod); s = s[T.universe(s)]
cols = [c for c in feature_columns(s) if s[c].notna().mean() > 0.3]
Y = rv5.stack().rename("rv5").reset_index().rename(columns={"level_0": "trade_date", "level_1": "ticker"})
S = s.merge(Y, on=["ticker", "trade_date"], how="left").replace([np.inf, -np.inf], np.nan)
GB = dict(max_depth=4, learning_rate=0.05, max_iter=300, min_samples_leaf=200, random_state=7)
preds = []
for d in sorted(IV.date.unique()):
    if d not in pos: continue
    cut = cal[max(0, pos[d] - 6)]
    tr = S[(S.trade_date < cut) & S.rv5.notna()]
    c = [x for x in cols if tr[x].nunique() > 1]
    mdl = HistGradientBoostingRegressor(**GB).fit(tr[c], np.log(tr.rv5.clip(0.02, 5)))
    te = S[S.trade_date == d]
    preds.append(pd.DataFrame({"ticker": te.ticker, "date": d, "pred": np.exp(mdl.predict(te[c]))}))
P = pd.concat(preds)

def ncdf(z): return 0.5 * (1 + math.erf(z / math.sqrt(2)))
def straddle(S0, K, T_, sg):
    if T_ <= 0: return abs(S0 - K)
    d1 = (math.log(S0 / K) + 0.5 * sg * sg * T_) / (sg * math.sqrt(T_)); d2 = d1 - sg * math.sqrt(T_)
    c = S0 * ncdf(d1) - K * ncdf(d2); return c + (c - S0 + K)

M = IV.merge(P, on=["ticker", "date"]).dropna(subset=["iv30"])
M["vol20"] = [vol20[t].get(d, np.nan) if t in vol20 else np.nan for t, d in zip(M.ticker, M.date)]
M["rv5"] = [rv5[t].get(d, np.nan) if t in rv5 else np.nan for t, d in zip(M.ticker, M.date)]
pl30, pl90 = [], []
for r in M.itertuples():
    i = pos.get(r.date)
    if i is None or i + 5 >= len(cal) or r.ticker not in W: pl30.append(np.nan); pl90.append(np.nan); continue
    s0, s1 = W[r.ticker].iloc[i], W[r.ticker].iloc[i + 5]
    if not (np.isfinite(s0) and np.isfinite(s1)): pl30.append(np.nan); pl90.append(np.nan); continue
    pl30.append(straddle(s1, s0, 25 / 365, r.iv30) / straddle(s0, s0, 30 / 365, r.iv30) - 1)
    v = r.iv90 if np.isfinite(r.iv90) else np.nan
    pl90.append(straddle(s1, s0, 85 / 365, v) / straddle(s0, s0, 90 / 365, v) - 1 if np.isfinite(v) else np.nan)
M["pl30"], M["pl90"] = pl30, pl90
M = M.dropna(subset=["pl30", "rv5"])
M.to_csv("research/iv_vs_mov_20261203/filas.csv", index=False)
print(f"filas con resultado: {len(M):,}, {M.date.nunique()} sesiones de entrada")

# ---- calidad de la previsión
ic = M.groupby("date").apply(lambda g: g.pred.corr(g.rv5, method="spearman"))
icv = M.groupby("date").apply(lambda g: g.vol20.corr(g.rv5, method="spearman"))
icw = M.groupby("date").apply(lambda g: g.iv30.corr(g.rv5, method="spearman"))
print(f"\nOrdenan el movimiento real a 5 cierres (correlación de rango media por día): modelo {ic.mean():.2f} | vol20 {icv.mean():.2f} | IV 30d {icw.mean():.2f}")
print(f"Realizado / IV (mediana): {(M.rv5 / M.iv30).median():.2f}")

# ---- ¿el exceso previsto sobre la IV se cobra?
for lab, num in (("modelo/IV", M.pred), ("vol20/IV", M.vol20), ("modelo−vol20 (sorpresa)", M.pred / M.vol20)):
    M["ratio"] = num / M.iv30 if "sorpresa" not in lab else num
    M["dec"] = M.groupby("date").ratio.transform(lambda x: pd.qcut(x.rank(method="first"), 10, labels=False))
    t = M.groupby("dec").agg(n=("pl30", "size"), real_iv=("rv5", lambda x: 0), pl30=("pl30", "median"), pl90=("pl90", "median"))
    t["real/IV"] = M.groupby("dec").apply(lambda g: (g.rv5 / g.iv30).median())
    d = M.groupby(["date", "dec"]).pl30.mean().unstack()
    rel = (d[9] - d.drop(columns=9).mean(axis=1))
    print(f"\n== Deciles por {lab} (0 = opciones caras para lo previsto, 9 = baratas) ==")
    print(t[["n", "real/IV", "pl30", "pl90"]].round(3).to_string())
    print(f"   Decil 9 − resto, P&L medio straddle 30d por día: {rel.mean()*100:+.1f} pts (días a favor {(rel > 0).mean():.0%} de {len(rel)})")
