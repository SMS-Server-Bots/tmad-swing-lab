"""Módulo de régimen de mercado — primera prueba con 2 años de Massive (25/11/2024–20/11/2026).

Pregunta: ¿alguna regla de mercado, conocida al cierre de t, anticipa hacia dónde va el mercado (y la cesta de
acciones de más movimiento, que es donde vive el TOP10) en las 5 sesiones siguientes?

Reglas FIJADAS ANTES de ver resultados (clásicas, sin ajustar parámetros):
  R1 SPY > media 200       R2 SPY > media 50        R3 retorno 20 sesiones de SPY > 0
  R4 retorno 5 sesiones de SPY < 0 (reversión)       R5 amplitud: > 50 % de acciones sobre su media 50
  R6 volatilidad de SPY 10 s < 60 s (calma)          R7 SPY > media 200 y retorno 5 s < 0 (comprar caídas en tendencia)
  R8 crédito: HYG/LQD > su media 50                  R9 RSP/SPY > su media 50 (amplitud ponderada)
Señal 1 = largo, 0 = corto. Entrada en la apertura de t+1, salida al cierre de t+5.
Cesta «más movimiento»: acciones ≥ 5 $, volumen medio ≥ 20 M$/día, decil superior de |retorno diario| medio 10 s.
Medidas: retorno medio a 5 sesiones cuando la regla dice largo y cuando dice corto; diferencia y t de Newey-West;
estrategia largo/corto frente a «siempre largo»; estabilidad en dos mitades.
"""
import numpy as np, pandas as pd

d = pd.read_pickle("/home/claude/data/massive/all.pkl")
d = d.sort_values(["ticker", "date"])
P = d.pivot(index="date", columns="ticker", values="c")
O = d.pivot(index="date", columns="ticker", values="o")
V = d.pivot(index="date", columns="ticker", values="v")
dates = P.index
H = 5


def fwd(sym):   # apertura t+1 -> cierre t+5
    return P[sym].shift(-H) / O[sym].shift(-1) - 1


spy = P["SPY"]
F = pd.DataFrame(index=dates)
F["R1_sobre_m200"] = spy > spy.rolling(200, min_periods=150).mean()
F["R2_sobre_m50"] = spy > spy.rolling(50).mean()
F["R3_mom20"] = spy.pct_change(20) > 0
F["R4_reversion5"] = spy.pct_change(5) < 0
stocks = P.loc[:, (P.notna().sum() > 400)]
above = (stocks > stocks.rolling(50).mean()).where(stocks.rolling(50).mean().notna())
F["R5_amplitud50"] = above.mean(axis=1) > 0.5
r = spy.pct_change()
F["R6_calma"] = r.rolling(10).std() < r.rolling(60).std()
F["R7_caida_en_tendencia"] = F.R1_sobre_m200 & (spy.pct_change(5) < 0)
cr = P["HYG"] / P["LQD"]; F["R8_credito"] = cr > cr.rolling(50).mean()
bw = P["RSP"] / spy; F["R9_rsp_spy"] = bw > bw.rolling(50).mean()
valid = spy.rolling(200, min_periods=150).mean().notna() & r.rolling(60).std().notna()
F = F[valid].iloc[:-H]

# cesta de más movimiento (decil de |ret| medio 10 s, líquidas)
ret = P.pct_change()
dv = (P * V).rolling(20).mean()
atr = ret.abs().rolling(10).mean()
# Solo acciones del universo de TMAD (categoría Stocks): sin ETF apalancados de una acción (NBIL, LITX…),
# que se deprecian por construcción y hundían la cesta (−1,15 % cada 5 sesiones en la primera pasada).
import sqlite3
tmad_stocks = set(pd.read_sql("select distinct ticker from snap where category='Stocks'",
                              sqlite3.connect("/home/claude/data/weekly/canon.sqlite")).ticker)
elig = (P >= 5) & (dv >= 20e6) & P.columns.isin(sorted(tmad_stocks))
fwd_all = P.shift(-H) / O.shift(-1) - 1
fwd_all = fwd_all.where(fwd_all.abs() < 0.8)
bask = []
for t in F.index:
    a = atr.loc[t].where(elig.loc[t]).dropna()
    if len(a) < 100:
        bask.append(np.nan); continue
    top = a[a >= a.quantile(0.9)].index
    bask.append(fwd_all.loc[t, top].mean())
F["cesta"] = bask
F["SPY"] = fwd("SPY").reindex(F.index)
F["QQQ"] = fwd("QQQ").reindex(F.index)
F["IWM"] = fwd("IWM").reindex(F.index)


def nw_t(x, lag=H):
    x = np.asarray(x, float); x = x[~np.isnan(x)]; n = len(x); e = x - x.mean(); v = e @ e / n
    for l in range(1, lag + 1):
        v += 2 * (1 - l / (lag + 1)) * (e[l:] @ e[:-l]) / n
    return x.mean() / np.sqrt(v / n)


half = F.index[len(F) // 2]
rows = []
for rule in [c for c in F.columns if c.startswith("R")]:
    s = F[rule].astype(bool)
    for tgt in ("SPY", "cesta"):
        y = F[tgt]
        pos = np.where(s, 1, -1) * y                       # largo si la regla dice 1, corto si 0
        diff = y[s].mean() - y[~s].mean()
        rows.append(dict(regla=rule, activo=tgt, dias_largo=int(s.sum()), dias_corto=int((~s).sum()),
                         r5_largo_pct=y[s].mean() * 100, r5_corto_pct=y[~s].mean() * 100, diferencia_pp=diff * 100,
                         t_estrategia=nw_t(pos.values), estrategia_pct=pos.mean() * 100,
                         siempre_largo_pct=y.mean() * 100,
                         mitad1_pct=pos[F.index < half].mean() * 100, mitad2_pct=pos[F.index >= half].mean() * 100))
R = pd.DataFrame(rows)
pd.set_option("display.width", 250)
print(f"Días evaluables: {len(F)} ({F.index.min()} → {F.index.max()}), mitad en {half}")
print(f"SPY medio a 5 s: {F.SPY.mean()*100:+.2f} %, cesta de más movimiento: {F.cesta.mean()*100:+.2f} %")
for tgt in ("SPY", "cesta"):
    print(f"\n=== {tgt}: largo/corto según la regla (retorno medio a 5 sesiones, %) ===")
    print(R[R.activo == tgt].drop(columns="activo").round(2).to_string(index=False))
R.to_csv("regimen_resultados.csv", index=False)
F.to_csv("regimen_senales.csv")
