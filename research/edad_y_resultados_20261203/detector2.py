import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
gapz = np.log(O / C.shift(1)) / sig
mvr = vr.where(liq).median(axis=1)
mg = gapz.where(liq).median(axis=1)
vri = vr.div(mvr, axis=0)                     # volumen relativo frente al del mercado ese día
gi = gapz.sub(mg, axis=0).abs()               # hueco propio (sin el del mercado), en σ
K = {"AAPL": ["2025-01-31", "2025-05-02", "2025-08-01", "2025-10-31"], "MSFT": ["2025-01-30", "2025-05-01", "2025-07-31", "2025-10-30"],
     "META": ["2025-01-30", "2025-05-01", "2025-07-31", "2025-10-30"], "NVDA": ["2025-02-27", "2025-05-29", "2025-08-28", "2025-11-20"],
     "TSLA": ["2025-01-30", "2025-04-23", "2025-07-24", "2025-10-23"], "AMZN": ["2025-02-07", "2025-05-02", "2025-08-01", "2025-10-31"],
     "GOOGL": ["2025-02-05", "2025-04-25", "2025-07-24", "2025-10-30"], "NFLX": ["2025-01-22", "2025-04-21", "2025-07-18", "2025-10-22"],
     "JPM": ["2025-01-15", "2025-04-11", "2025-07-15", "2025-10-14"]}
for t, ds in K.items():
    s = []
    for x in ds:
        d = x
        if d in C.index:
            r = vri[t].rolling(41, center=True, min_periods=1).rank(pct=True)
            s.append(f"{x[5:]} vri {vri.at[d,t]:.1f} (rango41 {r.at[d]:.2f}) gi {gi.at[d,t]:.1f}")
    print(t, " | ".join(s))
pd.to_pickle({"vri": vri, "gi": gi, "gapz": gapz}, "/home/claude/izz/det_aux.pkl")
