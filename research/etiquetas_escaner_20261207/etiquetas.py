"""Etiquetas del escáner TMAD tal como las usa Alessio (07/12/2026; caso VXX del 03/12): entrada al precio de la PRIMERA foto
del día con la señal (sesión regular), exceso frente a la media de todos los valores de esa misma pasada, al cierre del día,
del siguiente, a 2 y a 5 sesiones. 93 sesiones intradía (22/07–04/12). t por día (Newey-West)."""
import sqlite3, glob, sys
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from swing_lab.gex_strike_track import nw_t
s = pd.read_sql("select * from s", sqlite3.connect("/home/claude/izz/etiquetas.sqlite"))
s = s[s.session_type.fillna("").str.contains("regular|selective|paired", case=False) | s.session_type.isna()]
ts = pd.to_datetime(s.captured_at_utc, utc=True, format="ISO8601").dt.tz_convert("America/New_York")
etm = ts.dt.hour * 60 + ts.dt.minute
s = s[(etm >= 570) & (etm < 960)].copy()
s["run"] = s.day + "|" + ((pd.to_datetime(s.captured_at_utc, utc=True, format="ISO8601").dt.hour * 60 +
                            pd.to_datetime(s.captured_at_utc, utc=True, format="ISO8601").dt.minute - 35) // 60).astype(str)
for c in ("current_price", "otm_call_volume_z", "otm_put_volume_z", "long_score", "momentum_score"):
    s[c] = pd.to_numeric(s[c], errors="coerce")
s = s[s.current_price >= 3]
m = pd.read_pickle("/home/claude/data/massive/all.pkl")[["date", "ticker", "c"]]
extra = pd.concat(pd.read_csv(f, usecols=["date", "ticker", "c"]) for f in glob.glob("/tmp/labtest2/massive/grouped_daily_2026-1[12].csv.gz"))
m = pd.concat([m, extra]).drop_duplicates(["date", "ticker"], keep="last")
m = m[m.ticker.isin(set(s.ticker))]
Cl = m.pivot(index="date", columns="ticker", values="c").sort_index()
cal = list(Cl.index); pos = {d: i for i, d in enumerate(cal)}
def close_at(t, d, k):
    if d not in pos or pos[d] + k >= len(cal) or t not in Cl.columns: return np.nan
    return Cl.iat[pos[d] + k, Cl.columns.get_loc(t)]
s = s[s.day.isin(pos.keys())]
for k in (0, 1, 2, 5):
    tgt = {d: (cal[pos[d] + k] if pos[d] + k < len(cal) else None) for d in s.day.unique()}
    col = Cl.reindex(columns=sorted(set(s.ticker)))
    vals = []
    for t, d, p in zip(s.ticker, s.day, s.current_price):
        dd = tgt[d]; vals.append(col.at[dd, t] / p - 1 if dd is not None and t in col.columns else np.nan)
    s[f"r{k}"] = np.clip(vals, -0.6, 1.5)
    s[f"x{k}"] = s[f"r{k}"] - s.groupby("run")[f"r{k}"].transform("mean")
VOL = {"VXX", "UVXY", "VIXY", "UVIX", "VIXM", "VXZ", "SVXY", "SVIX"}
def ev(cond, lab, sign=1):
    e = s[cond].sort_values("captured_at_utc").drop_duplicates(["ticker", "day"])
    out = [f"{lab:<52} n {len(e):>5} ({e.day.nunique():>2} días)"]
    for k in (0, 1, 2, 5):
        d = (sign * e.groupby("day")[f"x{k}"].mean()).dropna()
        if len(d) < 8: out.append(f"{k}d —"); continue
        out.append(f"{k}d {sign*e[f'x{k}'].mean()*100:+.2f}% (t {nw_t(d.values, max(1, k)):+.1f}; sube {(e[f'r{k}']>0).mean()*100:.0f}%)")
    print("  ".join(out))
OS, UF = s.option_signal.fillna(""), s.unusual_flow_signal.fillna("")
etf = s.category.fillna("").str.contains("ETF", case=False)
print("Exceso SIN cambiar de signo (+ = mejor que la pasada), etiquetas exactas del escáner")
ev((OS == "Call Buying") & UF.str.contains("High Call GEX"), "Call Buying + (Very) High Call GEX [VXX 03/12]")
ev((OS == "Call Buying") & UF.str.contains("High Call GEX") & etf, "   · solo ETFs")
ev((OS == "Call Buying") & UF.str.contains("High Call GEX") & ~etf, "   · solo acciones")
ev((OS == "Call Buying"), "Call Buying")
ev((OS == "Call Buying") & (s.otm_call_volume_z >= 2), "Call Buying con z calls OTM ≥ 2")
ev((OS == "Put Buying") & UF.str.contains("High Put GEX"), "Put Buying + (Very) High Put GEX")
ev((OS == "Put Buying"), "Put Buying")
ev((OS == "Put Selling"), "Put Selling")
ev((OS == "Call Selling"), "Call Selling")
ev(UF == "Very High Call GEX", "Very High Call GEX")
ev(UF == "Very High Put GEX", "Very High Put GEX")
ev(s.long_score >= 20, "long_score ≥ 20")
ev(s.ticker.isin(VOL) & (OS == "Call Buying"), "Productos de volatilidad con Call Buying")
ev(s.ticker.isin(VOL), "Productos de volatilidad (todas las fotos)")
s.to_pickle("/home/claude/izz/etiquetas_eval.pkl")
