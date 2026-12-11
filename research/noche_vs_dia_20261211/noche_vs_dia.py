"""¿Cuánto del movimiento ocurre con el mercado cerrado (cierre → apertura) y cuánto en la sesión (apertura → cierre)?
18 meses de Massive, universo con opciones y líquido. Decil alto de ATR frente al resto. Medidas: parte de la varianza
diaria que viene del hueco; en los días grandes (|día| ≥ 2σ), qué parte del movimiento ya estaba hecha en la apertura;
y en resultados empresariales (8-K 2.02)."""
import glob, sqlite3
import numpy as np, pandas as pd
m = pd.read_pickle("/home/claude/data/massive/all.pkl")[["date", "ticker", "o", "h", "l", "c", "v"]]
ex = pd.concat(pd.read_csv(f, usecols=["date", "ticker", "o", "h", "l", "c", "v"]) for f in glob.glob("/tmp/mdtest/grouped_daily_2026-1[12].csv.gz"))
m = pd.concat([m, ex]).drop_duplicates(["date", "ticker"], keep="last")
UNI = {r[0] for r in sqlite3.connect("/home/claude/hc/eod.sqlite").execute("select distinct ticker from snap")}
m = m[m.ticker.isin(UNI)]
P = {k: m.pivot(index="date", columns="ticker", values=k).sort_index() for k in ("o", "h", "l", "c", "v")}
C, O = P["c"], P["o"]
liq = (C >= 5) & ((C * P["v"]).rolling(20, min_periods=10).mean() >= 10e6)
atr = ((P["h"] - P["l"]) / C * 100).rolling(10, min_periods=5).mean().shift(1)
on = np.log(O / C.shift(1)); intra = np.log(C / O); tot = np.log(C / C.shift(1))
sig = tot.rolling(20).std().shift(1)
q = atr.where(liq).rank(axis=1, pct=True)
F = pd.read_csv("/home/claude/sec_data/edgar_filings.csv.gz", dtype=str)
e = F[(F.form == "8-K") & F["items"].fillna("").str.contains("2.02", regex=False)]
earn = pd.Series(True, index=pd.MultiIndex.from_arrays([e.filing_date, e.ticker])).groupby(level=[0, 1]).first()
R = pd.DataFrame({"on": on.stack(), "in": intra.stack(), "tot": tot.stack(), "sig": sig.stack(), "q": q.stack()}).dropna()
R = R[R.index.get_level_values(0) >= "2025-06-01"]
idx = R.index
dates = list(C.index); nxt = {d: dates[i + 1] for i, d in enumerate(dates[:-1])}
ek = set(zip(e.filing_date, e.ticker)); ek |= {(nxt.get(d), t) for d, t in ek if nxt.get(d)}
R["res"] = [(d, t) in ek for d, t in idx]
def show(g, et):
    v_on, v_in = (g["on"] ** 2).sum(), (g["in"] ** 2).sum()
    big = g[g.tot.abs() >= 2 * g.sig]
    share = (big["on"] * np.sign(big.tot)).sum() / big.tot.abs().sum() if len(big) else np.nan
    print(f"{et:<46} valor-días {len(g):>8} | varianza del hueco {v_on/(v_on+v_in)*100:4.0f} % | días ≥ 2σ: {len(big):>6}, "
          f"hecho en la apertura {share*100:4.0f} %")
show(R[R.q >= 0.9], "los que más se mueven (decil alto de ATR)")
show(R[(R.q >= 0.9) & ~R.res], "   … sin resultados")
show(R[(R.q >= 0.9) & R.res], "   … día de resultados")
show(R[R.q < 0.5], "los que menos se mueven (mitad baja)")
show(R, "todos")
