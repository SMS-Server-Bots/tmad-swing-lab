"""Señales del Scanner como EVENTOS, con el método que funcionó en deriva_20261203 (03/12/2026). Fijado antes de mirar.
Entrada: APERTURA del día siguiente a la foto canónica (la foto es posterior al cierre). Salidas: cierre a 5 y 20 sesiones.
Referencia: media de los valores líquidos de EE. UU. (Massive) del mismo decil de volatilidad y tercio de tamaño, misma ventana.
Exceso a favor de la lectura de TMAD (+ = TMAD acierta). t semanal con Newey-West; mitades del periodo; mediana.
  E1 CORE pasa a ↑ (alcista) / a ↓ (bajista)
  E2 option_signal pasa a Call Buying (↑), Put Selling (↑), Put Buying (↓), Call Selling (↓)
  E3 unusual_flow_signal nuevo «Very High Call GEX» (↑) / «Very High Put GEX» (↓)
  E4 momentum en el decil más bajo del día + CALL SURGE (z ≥ 2) → rebote (↑)   [idea del tuit de DRAM]
  E5 CALL SURGE en día de caída (≤ −2 %) → ↑ ; PUT SURGE en día de subida (≥ +2 %) → ↓
  E6 long_score cruza por encima de 90 (↑) / por debajo de 10 (↓)
Con ~14 pruebas, solo cuenta |t| ≥ 2,5 con el mismo signo en las dos mitades."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from swing_lab import history as H, top10 as T

he, _ = H.load("/home/claude/hc")
e = he[["ticker", "trade_date", "trend", "option_signal", "unusual_flow_signal", "momentum_score", "long_score",
        "otm_call_volume_z", "otm_put_volume_z", "change_percent"]].copy()
for c in ("momentum_score", "long_score", "otm_call_volume_z", "otm_put_volume_z", "change_percent"):
    e[c] = pd.to_numeric(e[c], errors="coerce")
e = e.drop_duplicates(["ticker", "trade_date"]).sort_values(["ticker", "trade_date"])
g = e.groupby("ticker")
for c in ("trend", "option_signal", "unusual_flow_signal", "long_score"):
    e[c + "_p"] = g[c].shift(1)
e["mom_q"] = e.groupby("trade_date").momentum_score.rank(pct=True)

m = pd.read_pickle("/home/claude/data/massive/all.pkl"); m = m[m.ticker.str.fullmatch(r"[A-Z]{1,5}")]
O = m.pivot(index="date", columns="ticker", values="o").sort_index(); C = m.pivot(index="date", columns="ticker", values="c").sort_index()
V = m.pivot(index="date", columns="ticker", values="v").sort_index()
sig = np.log(C).diff().rolling(60, min_periods=60).std().shift(1)
dv = (C * V).rolling(20, min_periods=20).mean().shift(1)
liq = (C.shift(1) >= 5) & (dv >= 10e6) & sig.notna()
key = sig.where(liq).rank(axis=1, pct=True).mul(10).clip(upper=9.999).apply(np.floor) * 3 + \
      dv.where(liq).rank(axis=1, pct=True).mul(3).clip(upper=2.999).apply(np.floor)
dates = list(C.index); di = {d: i for i, d in enumerate(dates)}
R = {h: (C.shift(-h) / O - 1).clip(-0.8, 3) for h in (5, 20)}      # de la apertura de i al cierre de i+h-1
REF = {}
for h in R:
    lg = pd.DataFrame({"f": R[h].where(liq).stack(), "k": key.stack()}).dropna()
    REF[h] = lg.groupby([lg.index.get_level_values(0), "k"]).f.mean()

def outcome(t, d, sg):
    i = di.get(d)
    if i is None or i + 1 >= len(dates) or t not in C: return {}
    d1 = dates[i + 1]; k = key.at[d, t] if t in key else np.nan
    out = {}
    for h in R:
        r = R[h].at[d1, t] if t in R[h] else np.nan
        if np.isfinite(r) and np.isfinite(k) and (d1, k) in REF[h].index and i + h <= len(dates) - 1:
            out[f"x{h}"] = sg * (r - REF[h].loc[(d1, k)])
    return out

ev = {
    "E1 CORE pasa a ↑": ((e.trend == "↑") & (e.trend_p != "↑"), 1),
    "E1 CORE pasa a ↓": ((e.trend == "↓") & (e.trend_p != "↓"), -1),
    "E2 pasa a Call Buying": ((e.option_signal == "Call Buying") & (e.option_signal_p != "Call Buying"), 1),
    "E2 pasa a Put Selling": ((e.option_signal == "Put Selling") & (e.option_signal_p != "Put Selling"), 1),
    "E2 pasa a Put Buying": ((e.option_signal == "Put Buying") & (e.option_signal_p != "Put Buying"), -1),
    "E2 pasa a Call Selling": ((e.option_signal == "Call Selling") & (e.option_signal_p != "Call Selling"), -1),
    "E3 nuevo Very High Call GEX": ((e.unusual_flow_signal == "Very High Call GEX") & (e.unusual_flow_signal_p != "Very High Call GEX"), 1),
    "E3 nuevo Very High Put GEX": ((e.unusual_flow_signal == "Very High Put GEX") & (e.unusual_flow_signal_p != "Very High Put GEX"), -1),
    "E4 momentum hundido + CALL SURGE": ((e.mom_q <= 0.1) & (e.otm_call_volume_z >= 2), 1),
    "E5 CALL SURGE en día de caída": ((e.otm_call_volume_z >= 2) & (e.change_percent <= -2), 1),
    "E5 PUT SURGE en día de subida": ((e.otm_put_volume_z >= 2) & (e.change_percent >= 2), -1),
    "E6 long_score cruza 90 al alza": ((e.long_score >= 90) & (e.long_score_p < 90), 1),
    "E6 long_score cruza 10 a la baja": ((e.long_score <= 10) & (e.long_score_p > 10), -1),
}
days = sorted(e.trade_date.unique()); half = days[len(days) // 2]
print(f"Scanner {days[0]} → {days[-1]}; precios Massive hasta {dates[-1]}; mitad {half}\n")
rows = []
for lab, (msk, sg) in ev.items():
    x = e[msk.fillna(False)]
    res = [dict(date=r.trade_date, **outcome(r.ticker, r.trade_date, sg)) for r in x.itertuples()]
    X = pd.DataFrame(res)
    line = [f"{lab:<34} n={len(x):>5}"]
    for h, lag in ((5, 1), (20, 4)):
        if f"x{h}" not in X: line.append(f"{h}d —"); continue
        y = X.dropna(subset=[f"x{h}"])
        w = y.assign(wk=pd.to_datetime(y.date).dt.to_period("W")).groupby("wk")[f"x{h}"].mean()
        a, b = y[y.date < half][f"x{h}"].mean(), y[y.date >= half][f"x{h}"].mean()
        t = T.nw_t(w.values, lag)
        flag = " ◀" if abs(t) >= 2.5 and np.sign(a) == np.sign(b) else ""
        line.append(f"{h}d {y[f'x{h}'].mean()*100:+.2f}% (t {t:+.1f}; {a*100:+.2f}/{b*100:+.2f}; med {y[f'x{h}'].median()*100:+.2f}%, n {len(y)}){flag}")
        rows.append(dict(evento=lab, h=h, n=len(y), media=y[f"x{h}"].mean(), t=t, mitad1=a, mitad2=b))
    print("  ".join(line))
pd.DataFrame(rows).to_csv("research/eventos_scanner_20261203/resumen.csv", index=False)
