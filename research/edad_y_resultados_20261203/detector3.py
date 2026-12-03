"""Detector v3: el día de mayor volumen propio (frente al del mercado ese día) en ±25 sesiones, ≥ 1,5×, que no sea
tercer viernes (vencimientos/reequilibrios), con hueco propio ≥ 0,5σ o volumen propio ≥ 2,5×; y periodicidad trimestral."""
import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
aux = pd.read_pickle("/home/claude/izz/det_aux.pkl"); vri, gi, gapz = aux["vri"], aux["gi"], aux["gapz"]
dts = pd.to_datetime(pd.Series(C.index, index=C.index))
third_fri = (dts.dt.weekday == 4) & (dts.dt.day >= 15) & (dts.dt.day <= 21)
vmax = vri.rolling(51, center=True, min_periods=26).max()
cand = (vri >= 1.5) & (vri >= vmax) & ((gi >= 0.5) | (vri >= 2.5)) & liq
cand = cand & ~third_fri.values[:, None]
pos = {d: i for i, d in enumerate(C.index)}
st = cand.fillna(False).stack(); st = st[st]
E = pd.DataFrame({"date": st.index.get_level_values(0), "ticker": st.index.get_level_values(1)})
E["i"] = E.date.map(pos); E = E.sort_values(["ticker", "i"]).reset_index(drop=True)
BANDS = [(52, 74), (115, 137), (178, 200), (241, 263)]
per = np.zeros(len(E), bool); prev = np.full(len(E), np.nan)
for t, g in E.groupby("ticker"):
    ii = g.i.values
    for j, x in zip(g.index, ii):
        dd = np.abs(ii - x)
        per[j] = any(((dd >= a) & (dd <= b)).any() for a, b in BANDS)
E["periodico"] = per
E["vri"] = [vri.at[d, t] for d, t in zip(E.date, E.ticker)]
E["gapz"] = [gapz.at[d, t] for d, t in zip(E.date, E.ticker)]
E.to_pickle("/home/claude/izz/resultados_v3.pkl")
print("candidatos", len(E), "periódicos", int(E.periodico.sum()), "tickers", E[E.periodico].ticker.nunique())
d = E[E.periodico].groupby("ticker").i.diff().dropna()
print(pd.cut(d, [0, 40, 51, 56, 60, 63, 66, 70, 74, 110, 137, 1000]).value_counts().sort_index().to_string())
K = {"AAPL": ["2025-05-02", "2025-08-01", "2025-10-31"], "MSFT": ["2025-05-01", "2025-07-31", "2025-10-30"],
     "META": ["2025-05-01", "2025-07-31", "2025-10-30"], "NVDA": ["2025-02-27", "2025-05-29", "2025-08-28", "2025-11-20"],
     "TSLA": ["2025-04-23", "2025-07-24", "2025-10-23"], "AMZN": ["2025-05-02", "2025-08-01", "2025-10-31"],
     "GOOGL": ["2025-04-25", "2025-07-24", "2025-10-30"], "NFLX": ["2025-04-21", "2025-07-18", "2025-10-22"],
     "JPM": ["2025-04-11", "2025-07-15", "2025-10-14"]}
hit = tot = 0
for t, ds in K.items():
    gotp = set(E[(E.ticker == t) & E.periodico].date)
    tot += len(ds); hit += sum(x in gotp for x in ds)
    print(t, sum(x in gotp for x in ds), "/", len(ds), "| detectadas:", sorted(gotp))
print(f"recall megacaps {hit}/{tot}")
# por valor y año: cuántos «resultados» detecta (lo esperado son 4 al año)
y = E[E.periodico]; y = y.assign(a=y.date.str[:4])
print("por valor (2025, 2026 hasta nov):", y[y.a == "2025"].groupby("ticker").size().describe()[["mean", "50%"]].round(2).to_dict(),
      y[y.a == "2026"].groupby("ticker").size().describe()[["mean", "50%"]].round(2).to_dict())
