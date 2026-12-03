"""CALL/PUT SURGE visto DURANTE la sesión (caso CIBR 02/12: z 3,6 a las 15:43 Madrid, +1 M de GEX en 110 C).

Evento: primera foto intradía del día en que otm_call_volume_z (o put) supera el umbral. Entrada al precio de esa foto
(se conoce en ese momento). Salidas: cierre del día (foto canónica EOD; puede incluir after-hours), cierre siguiente y
5 sesiones. Exceso = retorno del ticker menos la media de todo el universo desde la misma foto. t con un valor por día.
"""
import sys, sqlite3
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from swing_lab import data as D, history as H, top10 as T

z = pd.read_sql("select * from z", sqlite3.connect("/home/claude/izz/iz.sqlite"))
for c in ("current_price", "otm_call_volume_z", "otm_put_volume_z", "gex_change"):
    z[c] = pd.to_numeric(z[c], errors="coerce")
ts = pd.to_datetime(z.captured_at_utc, utc=True, format="ISO8601")
z["mad"] = ts.dt.tz_convert("Europe/Madrid").dt.hour * 60 + ts.dt.tz_convert("Europe/Madrid").dt.minute
et = ts.dt.tz_convert("America/New_York"); z["etm"] = et.dt.hour * 60 + et.dt.minute
z = z[(z.etm >= 570) & (z.etm < 960) & (z.current_price >= 3)]
z["run"] = z.day + "|" + z.session_type

he, hi = H.load("/home/claude/hc")
eod = D.load_eod("/x", None, he); intra = D.load_intraday("/x", None, hi)
px = D.daily_prices(eod, intra)[["ticker", "date", "close"]].dropna()
cal = sorted(px.date.unique()); pos = {d: i for i, d in enumerate(cal)}
C = px.set_index(["ticker", "date"]).close

def fwd(day, k):
    i = pos.get(day); return cal[i + k] if i is not None and i + k < len(cal) else None

for k, name in ((0, "r0"), (1, "r1"), (5, "r5")):
    m = {d: fwd(d, k) for d in z.day.unique()}
    tgt = z.day.map(m)
    z[name] = np.array([C.get((t, d), np.nan) if d else np.nan for t, d in zip(z.ticker, tgt)]) / z.current_price - 1
for r in ("r0", "r1", "r5"):
    z[r] = z[r].clip(-0.6, 1.5)
    z["x" + r[1:]] = z[r] - z.groupby("run")[r].transform("mean")

def study(col, thr, early=None, extra=None, label=""):
    e = z[z[col] >= thr]
    if early: e = e[e.mad <= early]
    if extra is not None: e = e[extra(e)]
    e = e.sort_values("captured_at_utc").drop_duplicates(["ticker", "day"])      # primera vez del día
    out = [f"{label:<34} n={len(e):>5} días={e.day.nunique():>3}"]
    for x in ("x0", "x1", "x5"):
        dd = e.groupby("day")[x].mean().dropna()
        h = len(dd) // 2
        out.append(f"{x}: {dd.mean()*100:+.2f}% (t {T.nw_t(dd.values, 5 if x == 'x5' else 1):+.1f}; "
                   f"{dd.iloc[:h].mean()*100:+.2f}/{dd.iloc[h:].mean()*100:+.2f})")
    print("  ".join(out))

print("Exceso sobre el universo desde la foto de la señal. x0 = hasta el cierre del día, x1 = cierre siguiente, x5 = 5 sesiones")
print("(entre paréntesis: t y media 1ª/2ª mitad del periodo)\n")
for col, nm in (("otm_call_volume_z", "CALL"), ("otm_put_volume_z", "PUT")):
    for thr in (2, 3, 4, 5):
        study(col, thr, label=f"{nm} SURGE z≥{thr} (todo el día)")
    for thr in (3, 4):
        study(col, thr, early=17 * 60, label=f"{nm} SURGE z≥{thr} antes de 17:00")
    study(col, 3, extra=lambda e: e.gex_change > 20, label=f"{nm} z≥3 y GEX change > +20%")
    study(col, 3, extra=lambda e: e.gex_change < -20, label=f"{nm} z≥3 y GEX change < −20%")
    print()
c = z[(z.ticker == "CIBR") & (z.day == "2026-12-02")][["captured_at_utc", "current_price", "otm_call_volume_z", "gex_change", "r0", "r1"]]
print("CIBR 02/12:\n", c.to_string())
