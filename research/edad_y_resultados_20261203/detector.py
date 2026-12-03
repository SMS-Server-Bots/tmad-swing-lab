"""Detector de días de resultados a partir de precio y volumen (Massive, 2 años).
Candidato: volumen ≥ 2× la media de 20 días, hueco de apertura ≥ 1σ y máximo de volumen relativo en ±15 sesiones.
Es «de resultados» si hay otro candidato a una distancia trimestral (52–74, 115–137, 178–200 o 241–263 sesiones).
"""
import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *

VW = m.pivot(index="date", columns="ticker", values="vw").sort_index().reindex(index=C.index, columns=C.columns)
gapz = np.log(O / C.shift(1)) / sig
vrmax = vr.rolling(31, center=True, min_periods=1).max()
cand = (vr >= 2) & (gapz.abs() >= 1) & (vr >= vrmax) & liq
pos = {d: i for i, d in enumerate(C.index)}
st = cand.fillna(False).stack(); st = st[st]
E = pd.DataFrame({"date": st.index.get_level_values(0), "ticker": st.index.get_level_values(1)})
E["i"] = E.date.map(pos)
E = E.sort_values(["ticker", "i"]).reset_index(drop=True)
BANDS = [(52, 74), (115, 137), (178, 200), (241, 263)]
per = np.zeros(len(E), bool)
for t, g in E.groupby("ticker"):
    ii = g.i.values
    for j, x in zip(g.index, ii):
        dd = np.abs(ii - x)
        per[j] = any(((dd >= a) & (dd <= b)).any() for a, b in BANDS)
E["periodico"] = per
E["gapz"] = [gapz.at[d, t] for d, t in zip(E.date, E.ticker)]
E["vr"] = [vr.at[d, t] for d, t in zip(E.date, E.ticker)]
E.to_pickle("/home/claude/izz/candidatos_resultados.pkl")
print("candidatos", len(E), "periódicos", int(E.periodico.sum()), "tickers", E.ticker.nunique())
# distancia entre candidatos consecutivos del mismo valor
d = E.groupby("ticker").i.diff().dropna()
h = pd.cut(d, [0, 20, 40, 51, 56, 60, 63, 66, 70, 74, 90, 110, 137, 1000]).value_counts().sort_index()
print(h.to_string())
# validación con fechas conocidas (día de reacción)
K = {"AAPL": ["2025-01-31", "2025-05-02", "2025-08-01", "2025-10-31"], "MSFT": ["2025-01-30", "2025-05-01", "2025-07-31", "2025-10-30"],
     "META": ["2025-01-30", "2025-05-01", "2025-07-31", "2025-10-30"], "NVDA": ["2025-02-27", "2025-05-29", "2025-08-28", "2025-11-20"],
     "TSLA": ["2025-01-30", "2025-04-23", "2025-07-24", "2025-10-23"], "AMZN": ["2025-02-07", "2025-05-02", "2025-08-01", "2025-10-31"],
     "GOOGL": ["2025-02-05", "2025-04-25", "2025-07-24", "2025-10-30"], "NFLX": ["2025-01-22", "2025-04-21", "2025-07-18", "2025-10-22"],
     "JPM": ["2025-01-15", "2025-04-11", "2025-07-15", "2025-10-14"]}
hit = tot = 0
for t, ds in K.items():
    got = set(E[(E.ticker == t)].date.astype(str).str[:10])
    gotp = set(E[(E.ticker == t) & E.periodico].date.astype(str).str[:10])
    for x in ds:
        tot += 1; hit += x in gotp
    print(t, "conocidas detectadas:", sum(x in gotp for x in ds), "/4 | otros candidatos:", sorted(got - set(ds))[:6])
print(f"recall megacaps {hit}/{tot}")
