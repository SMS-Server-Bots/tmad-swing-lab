"""Robustez de E4 (momentum hundido + CALL SURGE → rebote a 20 sesiones): placebo sin surge, umbrales vecinos,
recorte de extremos, aciertos y por mes."""
import sys, io, contextlib
import numpy as np, pandas as pd
sys.path.insert(0, ".")
src = open("research/eventos_scanner_20261203/eventos.py").read().split("ev = {")[0]
with contextlib.redirect_stdout(io.StringIO()):
    exec(src)
def run(lab, msk, sg=1):
    x = e[msk.fillna(False)]
    X = pd.DataFrame([dict(date=r.trade_date, ticker=r.ticker, **outcome(r.ticker, r.trade_date, sg)) for r in x.itertuples()])
    y = X.dropna(subset=["x20"]) if "x20" in X else X
    if len(y) < 20: print(f"{lab:<46} n={len(y)}"); return y
    w = y.assign(wk=pd.to_datetime(y.date).dt.to_period("W")).groupby("wk").x20.mean()
    tr = y[(y.x20 > y.x20.quantile(0.02)) & (y.x20 < y.x20.quantile(0.98))]
    print(f"{lab:<46} n={len(y):>4} días={y.date.nunique():>3} | 20d {y.x20.mean()*100:+.2f}% (t {T.nw_t(w.values, 4):+.1f}) "
          f"| sin 2%+2% extremos {tr.x20.mean()*100:+.2f}% | mediana {y.x20.median()*100:+.2f}% | aciertos {(y.x20 > 0).mean():.0%}")
    return y
y = run("E4: decil más bajo de momentum + call z ≥ 2", (e.mom_q <= 0.1) & (e.otm_call_volume_z >= 2))
run("Placebo: decil más bajo de momentum, call z < 0", (e.mom_q <= 0.1) & (e.otm_call_volume_z < 0))
run("Placebo: decil más bajo de momentum, todos", (e.mom_q <= 0.1))
run("Momentum ≤ 20 % + call z ≥ 2", (e.mom_q <= 0.2) & (e.otm_call_volume_z >= 2))
run("Momentum ≤ 10 % + call z ≥ 1,5", (e.mom_q <= 0.1) & (e.otm_call_volume_z >= 1.5))
run("Momentum ≤ 10 % + call z ≥ 3", (e.mom_q <= 0.1) & (e.otm_call_volume_z >= 3))
run("Momentum ≤ 5 % + call z ≥ 2", (e.mom_q <= 0.05) & (e.otm_call_volume_z >= 2))
run("Momentum 40–60 % + call z ≥ 2 (control)", (e.mom_q.between(0.4, 0.6)) & (e.otm_call_volume_z >= 2))
run("Espejo: momentum ≥ 90 % + put z ≥ 2 → baja", (e.mom_q >= 0.9) & (e.otm_put_volume_z >= 2), -1)
run("Momentum ≤ 10 % + put z ≥ 2 (¿también rebota?)", (e.mom_q <= 0.1) & (e.otm_put_volume_z >= 2))
print("\nE4 por mes de la señal:")
print(y.assign(mes=y.date.str[:7]).groupby("mes").x20.agg(["size", "mean", "median"]).round(4).to_string())
y.to_csv("research/eventos_scanner_20261203/e4_eventos.csv", index=False)

# Criterio de opciones (calls): ¿sube ≥ 1σ de 20 días desde la apertura siguiente en algún cierre de los 20?
def up1s(t, d):
    i = di.get(d)
    if i is None or i + 21 >= len(dates) or t not in C: return np.nan
    p0 = O.at[dates[i + 1], t]; s = sig.at[d, t] * np.sqrt(20)
    if not (np.isfinite(p0) and np.isfinite(s)): return np.nan
    return float(np.nanmax(C[t].iloc[i + 1:i + 21].values / p0 - 1) >= s)
for lab, msk in (("E4", (e.mom_q <= 0.1) & (e.otm_call_volume_z >= 2)), ("Momentum ≤ 10 % sin surge", (e.mom_q <= 0.1) & (e.otm_call_volume_z < 0)),
                 ("Todos los del Scanner", e.mom_q.notna())):
    x = e[msk.fillna(False)]
    if len(x) > 4000: x = x.sample(4000, random_state=1)
    v = np.array([up1s(r.ticker, r.trade_date) for r in x.itertuples()])
    print(f"{lab:<28} sube ≥ 1σ en 20 sesiones: {np.nanmean(v):.0%} (n {np.isfinite(v).sum()})")
