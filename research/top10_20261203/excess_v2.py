"""TOP10 V2: elegir por EXCESO sobre el universo (selección), 5 largos + 5 cortos fijos.

V1 predice si una acción toca el objetivo antes que el stop: en un mes bajista eso es "todo corto" (régimen, no
selección). V2 predice R del lado menos el R medio del universo ese día y lado, y toma los 5 mejores de cada lado,
así el resultado no depende de hacia dónde vaya el mercado. Walk-forward con la historia completa de GitHub.
"""
import sys
import numpy as np, pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import HistGradientBoostingRegressor

sys.path.insert(0, ".")
from swing_lab import data as D, history as H, labels as LB, top10 as T
from swing_lab.store import build, feature_columns

CACHE = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/hc"
he, hi = H.load(CACHE)
eod = D.load_eod("/nonexistent", None, he); intra = D.load_intraday("/nonexistent", None, hi)
px = D.daily_prices(eod, intra)
s = build(eod); L = LB.add_labels(s, px)
cols = [c for c in feature_columns(s) if s[c].notna().mean() > 0.05]
U = s[T.universe(s)].merge(L, on=["ticker", "trade_date"], how="left")
U = U[U.long_R.notna() & U.short_R.notna()].copy()
for side in ("long", "short"):
    U[f"{side}_X"] = U[f"{side}_R"] - U.groupby("trade_date")[f"{side}_R"].transform("mean")
print(f"universo con etiqueta: {len(U):,} casos, {U.trade_date.nunique()} sesiones "
      f"({U.trade_date.min()} → {U.trade_date.max()})")

GB = dict(max_depth=3, learning_rate=0.05, max_iter=200, min_samples_leaf=300, l2_regularization=1.0, random_state=7)
sis = np.sort(U.si.unique()); first = sis[0] + T.MIN_TRAIN_SESSIONS
rows, ics, models, last = [], [], None, None
for si in sis[sis >= first]:
    if models is None or si - last >= T.REFIT:
        tr = U[U.si + LB.HORIZON + 1 < si]
        c = [x for x in cols if tr[x].nunique() > 1]
        models = {sd: HistGradientBoostingRegressor(**GB).fit(tr[c], tr[f"{sd}_X"]) for sd in ("long", "short")}
        mc, last = c, si
    day = U[U.si == si].copy()
    for sd in ("long", "short"):
        day[f"p_{sd}"] = models[sd].predict(day[mc])
        ic = spearmanr(day[f"p_{sd}"], day[f"{sd}_X"]).statistic
        ics.append((day.trade_date.iloc[0], sd, ic))
    lo, sh = day.nlargest(5, "p_long"), day.nlargest(5, "p_short")
    rng = np.random.default_rng(int(si))
    rl, rs = day.sample(5, random_state=int(rng.integers(1e9))), day.sample(5, random_state=int(rng.integers(1e9)))
    rows.append({"date": day.trade_date.iloc[0],
                 "v2_long": lo.long_X.mean(), "v2_short": sh.short_X.mean(),
                 "v2": np.r_[lo.long_X, sh.short_X].mean(),
                 "v2_raw_R": np.r_[lo.long_R, sh.short_R].mean(),
                 "rnd": np.r_[rl.long_X, rs.short_X].mean()})
R = pd.DataFrame(rows); IC = pd.DataFrame(ics, columns=["date", "side", "ic"])

def line(name, x):
    x = x.dropna(); h = len(x) // 2
    print(f"{name:<14} sesiones {len(x):>3}  exceso medio {x.mean():+.3f} R  t(NW) {T.nw_t(x.values, LB.HORIZON):+.2f}  "
          f"1ª mitad {x.iloc[:h].mean():+.3f}  2ª mitad {x.iloc[h:].mean():+.3f}")

print("\nCartera 5 largos + 5 cortos, exceso sobre el universo (R por operación, media diaria):")
for k in ("v2", "v2_long", "v2_short", "rnd"):
    line(k, R[k])
print(f"(R bruto de V2, con mercado: {R.v2_raw_R.mean():+.3f})")
print("\nCorrelación de rango diaria predicción↔exceso (IC), todo el universo:")
for sd, g in IC.groupby("side"):
    line("IC " + sd, g.set_index("date").ic)
R.to_csv("research/top10_20261203/v2_daily.csv", index=False); IC.to_csv("research/top10_20261203/v2_ic.csv", index=False)
