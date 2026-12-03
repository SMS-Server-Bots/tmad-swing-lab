"""Contagio ETF → acciones con 2 años de Massive (03/12/2026, fijado antes de mirar).
Cada acción se asigna cada mes a su ETF sectorial más correlacionado (120 días previos) entre 24 ETF principales.
L1 «se quedó atrás»: el ETF sube ≥ 1σ (del ETF) y la acción queda ≥ 1σ (suya) por debajo de lo que le tocaba por beta → ¿alcanza
   después? (signo + = sube más que sus pares). L1' espejo: el ETF cae ≥ 1σ y la acción aguanta ≥ 1σ por encima → ¿cae después?
L2 inercia sectorial: ETF en el 20 % mejor de los 24 por retorno de 5 días → sus acciones (signo + = suben más); 20 % peor → bajan.
L3 el mercado manda: QQQ/SPY suben ≥ 1σ y la acción no acompaña (como L1 con el índice)."""
import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
ETF = ["XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "XLRE", "XLC", "SMH", "XBI", "KRE", "XHB", "XRT",
       "GDX", "IWM", "QQQ", "SPY", "IGV", "XOP", "ITA", "TAN"]
ETF = [e for e in ETF if e in C.columns]
R = np.log(C).diff()
stocks = [t for t in C.columns if t not in ETF]
months = sorted({d[:7] for d in C.index})
assign, beta = {}, {}
for mth in months:
    d0 = [d for d in C.index if d[:7] == mth][0]; i0 = C.index.get_loc(d0)
    if i0 < 120: continue
    w = R.iloc[i0 - 120:i0]
    E = w[ETF]; S = w[stocks]
    ok = S.notna().sum() >= 100
    S = S.loc[:, ok]
    Sz = (S - S.mean()) / S.std(); Ez = (E - E.mean()) / E.std()
    corr = (Sz.fillna(0).T @ Ez.fillna(0)) / (len(w) - 1)
    best = corr.idxmax(axis=1)
    for t, e in best.items():
        b = np.cov(S[t].fillna(0), E[e].fillna(0))[0, 1] / E[e].var()
        assign[(mth, t)] = e; beta[(mth, t)] = b
print(f"asignaciones: {len(assign):,} (acción, mes); ETF usados: {len(ETF)}")
A = pd.DataFrame([(m_, t, e, beta[(m_, t)]) for (m_, t), e in assign.items()], columns=["m", "ticker", "etf", "beta"])
# matrices diarias: ETF asignado y beta para cada (día, acción)
mon = pd.Series([d[:7] for d in C.index], index=C.index)
etf_ret = R[ETF]; etf_sig = sig[ETF]
EMAP = A.pivot(index="m", columns="ticker", values="etf").reindex(mon.values); EMAP.index = C.index
BMAP = A.pivot(index="m", columns="ticker", values="beta").reindex(mon.values); BMAP.index = C.index
cols = [c for c in EMAP.columns if c in C.columns]
EMAP, BMAP = EMAP[cols], BMAP[cols]
er = pd.DataFrame(np.nan, index=C.index, columns=cols); ez = er.copy()
for e in ETF:
    mk = EMAP == e
    er = er.mask(mk, np.broadcast_to(etf_ret[e].values[:, None], er.shape))
    ez = ez.mask(mk, np.broadcast_to((etf_ret[e] / etf_sig[e]).values[:, None], er.shape))
lag = (R[cols] - BMAP * er) / sig[cols]
full = lambda x: x.reindex(index=C.index, columns=C.columns)
study("L1 ETF ≥ +1σ y la acción se queda ≥ 1σ atrás → alcanza", full((ez >= 1) & (lag <= -1)) & liq, 1)
study("L1' ETF ≤ −1σ y la acción aguanta ≥ 1σ arriba → cae", full((ez <= -1) & (lag >= 1)) & liq, -1)
study("   control: ETF ≥ +1σ y la acción acompaña (|desfase| < 0,5σ)", full((ez >= 1) & (lag.abs() < 0.5)) & liq, 1)
e5 = np.log(C[ETF] / C[ETF].shift(5)); q5 = e5.rank(axis=1, pct=True)
qm = pd.DataFrame(np.nan, index=C.index, columns=cols)
for e in ETF:
    qm = qm.mask(EMAP == e, np.broadcast_to(q5[e].values[:, None], qm.shape))
study("L2 su ETF en el 20 % mejor a 5 días → suben", full(qm >= 0.8) & liq, 1)
study("L2' su ETF en el 20 % peor a 5 días → bajan", full(qm <= 0.2) & liq, -1)
for ix in ("QQQ", "SPY"):
    z = (R[ix] / sig[ix]).values[:, None]
    lagi = (R[cols] - BMAP.where(EMAP == ix) * 0 - R[ix].values[:, None]) / sig[cols]   # desfase simple frente al índice
    study(f"L3 {ix} ≥ +1σ y la acción ≥ 1σ por debajo → alcanza", full(pd.DataFrame(np.broadcast_to(z >= 1, lagi.shape), index=C.index, columns=cols) & (lagi <= -1)) & liq, 1)
