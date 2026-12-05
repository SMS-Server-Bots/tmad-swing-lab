import sys
sys.path.insert(0, "research/masivo_20261203"); sys.path.insert(0, ".")
from motor import *
VW = m.pivot(index="date", columns="ticker", values="vw").sort_index().reindex(index=C.index, columns=C.columns)
J = pd.read_pickle("/home/claude/izz/edad.pkl")["JOVEN"] & liq
fail = ((dz >= 1) & (vr >= 2) & (C < VW)).fillna(False)
prev = fail.shift(1).fillna(False).astype(bool)
for k in range(2, 11): prev |= fail.shift(k).fillna(False).astype(bool)
ev = fail & prev & J
rows, _ = study("Segundo fallo en joven", ev, sign=-1)
st = ev.stack(); st = st[st]; keep = pd.DataFrame(False, index=C.index, columns=C.columns); last = {}; pos = {d: i for i, d in enumerate(C.index)}
for d, t in st.index:
    if t not in last or pos[d] - last[t] >= 20: keep.at[d, t] = True; last[t] = pos[d]
study("  1 por valor / 20 ses.", keep, sign=-1)
study("  precio ≥ 10 $", ev & (C.shift(1) >= 10), sign=-1)
study("  entrando 2 días tarde", ev.shift(2).fillna(False).astype(bool), sign=-1)
r = rows.dropna(subset=["x20"]).copy(); lo, hi = r.x20.quantile([0.02, 0.98])
print(f"sin extremos 2 %: {r.x20.clip(lo, hi).mean()*100:+.2f} % | valores distintos {r.ticker.nunique()} de {len(r)}")
r["q"] = pd.to_datetime(r.date).dt.to_period("Q")
print(r.groupby("q").x20.agg(["count", "mean"]).assign(mean=lambda d: (d["mean"]*100).round(1)).T.to_string())
top = r.groupby("ticker").x20.sum().sort_values(ascending=False)
print("10 valores que más suman:", f"{top.head(10).sum()/r.x20.sum()*100:.0f} %", list(top.head(10).index))
# absoluto
rr = np.array([(C.shift(-20) / O.shift(-1) - 1).at[d, t] for d, t in zip(r.date, r.ticker)]); rr = rr[np.isfinite(rr)]
print(f"absoluto 20 ses.: media {rr.mean()*100:+.1f} %, mediana {np.median(rr)*100:+.1f} %, cae {np.mean(rr<0)*100:.0f} %")
