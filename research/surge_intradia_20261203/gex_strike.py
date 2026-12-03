"""Acumulación de GEX en UN strike fuera de dinero (caso CIBR 02/12: 110 C pasa de 0,75 M a 1,54 M en la primera foto,
~30 % del GEX absoluto del ticker, 10 % OTM). ¿Anticipa subida (calls) o bajada (puts)?
Entrada al precio de la foto en que se ve; exceso sobre la media de todo el universo de esa misma pasada GEX."""
import sys, sqlite3
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from swing_lab import data as D, history as H, top10 as T

f = pd.read_sql("select * from f", sqlite3.connect("/home/claude/izz/gx.sqlite"))
f["current_price"] = (f.c_strike / (1 + f.c_otm)).fillna(f.p_strike / (1 + f.p_otm))
ts = pd.to_datetime(f.captured_at_utc, utc=True, format="ISO8601")
et = ts.dt.tz_convert("America/New_York"); f["etm"] = et.dt.hour * 60 + et.dt.minute
f = f[(f.etm >= 570) & (f.etm < 960) & (f.current_price >= 3)].copy()
f["run"] = f.day + "|" + ((ts.dt.hour * 60 + ts.dt.minute - 35) // 60).astype(str)
f["first_run"] = f.run == f.groupby("day").run.transform("min")
f["c_share"] = f.c_gex_change_abs / f.tot_abs; f["p_share"] = -f.p_gex_change_abs / f.tot_abs

he, hi = H.load("/home/claude/hc")
eod = D.load_eod("/x", None, he); intra = D.load_intraday("/x", None, hi)
px = D.daily_prices(eod, intra)[["ticker", "date", "close"]].dropna()
cal = sorted(px.date.unique()); pos = {d: i for i, d in enumerate(cal)}; C = px.set_index(["ticker", "date"]).close
for k, nm in ((0, "r0"), (1, "r1"), (5, "r5")):
    m = {d: (cal[pos[d] + k] if d in pos and pos[d] + k < len(cal) else None) for d in f.day.unique()}
    tgt = f.day.map(m)
    f[nm] = (np.array([C.get((t, d), np.nan) if d else np.nan for t, d in zip(f.ticker, tgt)]) / f.current_price - 1).clip(-0.6, 1.5)
    f["x" + nm[1:]] = f[nm] - f.groupby("run")[nm].transform("mean")

def study(mask, label, sign=1):
    e = f[mask].sort_values("captured_at_utc").drop_duplicates(["ticker", "day"])
    out = [f"{label:<46} n={len(e):>5} días={e.day.nunique():>3}"]
    for x in ("x0", "x1", "x5"):
        dd = (sign * e.groupby("day")[x].mean()).dropna(); h = len(dd) // 2
        out.append(f"{x}: {dd.mean()*100:+.2f}% (t {T.nw_t(dd.values, 5 if x == 'x5' else 1):+.1f}; "
                   f"{dd.iloc[:h].mean()*100:+.2f}/{dd.iloc[h:].mean()*100:+.2f})")
    print("  ".join(out))

print("Exceso a favor de la dirección esperada (calls → subida, puts → bajada). (t; 1ª/2ª mitad)\n")
for sh in (0.1, 0.2, 0.3, 0.5):
    study(f.c_share >= sh, f"CALL OTM: un strike suma ≥{sh:.0%} del GEX")
    study((f.c_share >= sh) & f.first_run, f"  … visto en la 1ª pasada del día")
for sh in (0.1, 0.2, 0.3, 0.5):
    study(f.p_share >= sh, f"PUT OTM: un strike resta ≥{sh:.0%} del GEX", sign=-1)
    study((f.p_share >= sh) & f.first_run, f"  … visto en la 1ª pasada del día", sign=-1)
print("\nCIBR 02/12:", f[(f.ticker == "CIBR") & (f.day == "2026-12-02")][["captured_at_utc", "c_strike", "c_otm", "c_gex_change_abs", "c_share"]].round(3).to_string())

# ---- Control: ¿es solo reversión de un movimiento fuerte? Retorno previo = cierre anterior → foto de la señal.
prev = {d: cal[pos[d] - 1] for d in f.day.unique() if d in pos and pos[d] > 0}
pc = np.array([C.get((t, prev.get(d)), np.nan) for t, d in zip(f.ticker, f.day)])
f["prior"] = f.current_price / pc - 1
f["pq"] = f.groupby("run").prior.transform(lambda x: pd.qcut(x.rank(method="first"), 10, labels=False) if x.notna().sum() >= 50 else np.nan)
for x in ("x1", "x5"):
    f[x + "c"] = f[x] - f.groupby(["run", "pq"])[x].transform("mean")
print("\nControl por movimiento previo (exceso frente a valores del mismo decil de retorno previo en la misma pasada):")
for lab, msk, sg in (("CALL ≥50%", f.c_share >= 0.5, 1), ("CALL ≥30%", f.c_share >= 0.3, 1),
                     ("PUT ≥50%", f.p_share >= 0.5, -1), ("PUT ≥30%", f.p_share >= 0.3, -1)):
    e = f[msk].sort_values("captured_at_utc").drop_duplicates(["ticker", "day"])
    r = [f"{lab:<10} n={len(e):>4} retorno previo medio {e.prior.mean()*100:+.1f}% (decil medio {e.pq.mean():.1f})"]
    for x in ("x1", "x5", "x1c", "x5c"):
        dd = (sg * e.groupby("day")[x].mean()).dropna()
        r.append(f"{x}: {dd.mean()*100:+.2f}% (t {T.nw_t(dd.values, 5 if '5' in x else 1):+.1f})")
    print("  ".join(r))
