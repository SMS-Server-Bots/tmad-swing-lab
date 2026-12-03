import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
VW = m.pivot(index="date", columns="ticker", values="vw").sort_index().reindex(index=C.index, columns=C.columns)
n = len(C.index); idx = np.arange(n)
seen = C.notna(); fs = seen.values.argmax(axis=0).astype(float); fs[~seen.values.any(axis=0)] = np.nan
NEW = pd.DataFrame(np.broadcast_to((fs >= 25)[None, :], C.shape), index=C.index, columns=C.columns)
was_liq = liq.shift(135).fillna(False).astype(bool)
ok = pd.Series(idx >= 135, index=C.index).values[:, None]
JOVEN = (NEW | (~was_liq & ok))                 # salido a bolsa desde 2025, o no era líquido hace 135 sesiones
VET = ~NEW & was_liq
day = C / C.shift(1) - 1
sob = (day >= 0.07) & (vr >= 3) & (C < VW) & liq
pd.to_pickle({"JOVEN": JOVEN, "VET": VET}, "/home/claude/izz/edad.pkl")
rows, _ = study("SOBREEXT en JOVEN", sob & JOVEN, sign=-1)
study("SOBREEXT en VETERANO", sob & VET, sign=-1)
# una por valor cada 20 sesiones
st = (sob & JOVEN).fillna(False).stack(); st = st[st]
keep = pd.DataFrame(False, index=C.index, columns=C.columns); last = {}; pos = {d: i for i, d in enumerate(C.index)}
for d, t in st.index:
    if t not in last or pos[d] - last[t] >= 20: keep.at[d, t] = True; last[t] = pos[d]
study("JOVEN, 1 por valor/20 ses.", keep, sign=-1)
study("JOVEN, precio ≥ 10 $", sob & JOVEN & (C.shift(1) >= 10), sign=-1)
for k in (1, 3):
    study(f"JOVEN, entrando {k} días más tarde", (sob & JOVEN).shift(k).fillna(False).astype(bool), sign=-1)
r = rows.dropna(subset=["x20"]).copy()
lo, hi = r.x20.quantile([0.02, 0.98])
print(f"\nsin el 2 % de extremos (20d): {r.x20.clip(lo, hi).mean()*100:+.2f}%  | valores distintos: {r.ticker.nunique()} de {len(r)} eventos")
r["mes"] = pd.to_datetime(r.date).dt.to_period("Q")
print("por trimestre (20d, a favor de la caída):")
print(r.groupby("mes").x20.agg(["count", "mean", "median"]).assign(mean=lambda d: (d["mean"]*100).round(1), median=lambda d: (d["median"]*100).round(1)).to_string())
top = r.groupby("ticker").x20.sum().sort_values(ascending=False)
print("aportación de los 10 valores que más suman:", f"{top.head(10).sum()/r.x20.sum()*100:.0f}% del total", list(top.head(10).index))
