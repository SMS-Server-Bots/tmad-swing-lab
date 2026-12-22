"""Versión de VENCIMIENTO CORTO con el mapa de calor del bot (volumen por contrato y vencimiento, todos los valores,
sesiones del 06/11 al 04/12/2026). Por valor y sesión: volumen de puts OTM (≥ 3 % fuera) que vencen en ≤ 7 días.
Anomalía = ese volumen ≥ 3 × su mediana de las sesiones anteriores (mínimo 5) y ≥ 500 contratos. Grupos fijados antes:
sin movimiento del precio (|z día| < 0,5), tras caída (≤ −1σ); referencia: el resto. Comparación: misma anomalía en
puts de más de 20 días. Resultado: exceso sobre beta × SPY a 1, 3 y 5 sesiones desde el cierre."""
import glob, json, sqlite3, sys, zlib
import numpy as np, pandas as pd
sys.path.insert(0, "/home/claude/tmad-swing-lab")
from swing_lab.gex_strike_track import nw_t

SIDE = sys.argv[1] if len(sys.argv) > 1 else 'put'
print('lado:', SIDE)
rows = []
for f in sorted(glob.glob("/home/claude/s22/flow/2026-W*/flow_*.sqlite")):
    con = sqlite3.connect(f"file:{f}?mode=ro", uri=True)
    for t, sd, blob in con.execute("select ticker, session_date, contracts_blob from option_heatmap_snapshots where side=? and session_date >= '2026-11-06'", (SIDE,)):
        d = json.loads(zlib.decompress(blob))
        dte = np.asarray(d.get("dte", []), float); vol = np.asarray(d.get("volume", []), float); otm = np.asarray(d.get("otm", []), float)
        if not len(dte): continue
        vol = np.nan_to_num(vol)
        o = (otm >= 0.03) if SIDE == 'call' else (otm <= -0.03 if np.nanmin(otm) < 0 else otm >= 0.03)   # OTM
        rows.append(dict(t=t, d=sd, corto=vol[(dte <= 7) & o].sum(), largo=vol[(dte > 20) & o].sum(), total=vol.sum()))
    con.close()
P = pd.DataFrame(rows).drop_duplicates(["t", "d"], keep="last").sort_values(["t", "d"])
for c in ("corto", "largo"):
    med = P.groupby("t")[c].transform(lambda s: s.shift(1).rolling(15, min_periods=5).median())
    P[f"{c}_x"] = P[c] / med.replace(0, np.nan)
print("valor-sesiones:", len(P), "| sesiones:", P.d.nunique(), P.d.min(), "–", P.d.max())

m = pd.read_pickle("/home/claude/s22/P.pkl")[["date","ticker","c"]]
m = m.drop_duplicates(["date", "ticker"], keep="last"); m = m[m.ticker.isin(set(P.t) | {"SPY"})]
C = m.pivot(index="date", columns="ticker", values="c").sort_index(); cal = list(C.index); pos = {d: i for i, d in enumerate(cal)}
lr = np.log(C).diff(); sig = lr.rolling(20).std().shift(1)
beta = (lr.rolling(60, min_periods=40).cov(lr["SPY"]).div(lr["SPY"].rolling(60, min_periods=40).var(), axis=0)).clip(0, 4)
out = []
for r in P.itertuples():
    if r.d not in pos or r.t not in C.columns or r.t == "SPY": continue
    i = pos[r.d]; c0 = C.at[r.d, r.t]; s = sig.at[r.d, r.t]
    if not (np.isfinite(c0) and c0 >= 5 and s > 0): continue
    b = beta.at[r.d, r.t]; b = 1.0 if not np.isfinite(b) else b
    rec = dict(d=r.d, t=r.t, corto=r.corto, cx=r.corto_x, largo=r.largo, lx=r.largo_x, z0=np.log(c0 / C[r.t].iloc[i - 1]) / s)
    for h in (1, 3, 5):
        rec[f"x{h}"] = ((C[r.t].iloc[i + h] / c0 - 1) - b * (C["SPY"].iloc[i + h] / C.at[r.d, "SPY"] - 1)) if i + h < len(cal) else np.nan
    out.append(rec)
X = pd.DataFrame(out)

def line(g, et):
    s = [f"{et:<58} n {len(g):>5}"]
    for h in (1, 3, 5):
        x = g[g[f"x{h}"].notna()]; by = x.groupby("d")[f"x{h}"].mean()
        s.append(f"{h}d {x[f'x{h}'].mean()*100:+5.2f} % (t {nw_t(by.values, max(h-1,1)):+.1f}, {x.d.nunique()} ses.)")
    return " | ".join(s)

an_c = (X.cx >= 3) & (X.corto >= 500); an_l = (X.lx >= 3) & (X.largo >= 500)
print(line(X[~an_c & X.cx.notna()], f"referencia (sin anomalía en {SIDE}s cortos)"))
print(line(X[an_c & (X.z0.abs() < 0.5)], f"{SIDE}s CORTOS anómalos SIN movimiento"))
print(line(X[an_c & (X.z0 <= -1)], f"{SIDE}s CORTOS anómalos tras CAÍDA"))
print(line(X[an_c & (X.z0 >= 1)], f"{SIDE}s CORTOS anómalos tras SUBIDA"))
print(line(X[an_l & (X.z0.abs() < 0.5)], f"comparación: {SIDE}s LARGOS (> 20 d) anómalos sin movimiento"))
print(line(X[an_c & (X.z0.abs() < 0.5) & (X.cx >= 5)], f"{SIDE}s CORTOS ≥ 5× su mediana, sin movimiento"))
for lab, q in (("YA VISTO (<= 03/12)", X.d <= "2026-12-03"), ("NUEVO (>= 04/12)", X.d >= "2026-12-04")):
    print("\n##", lab, X[q].d.nunique(), "sesiones")
    print(line(X[q & ~an_c & X.cx.notna()], "referencia"))
    print(line(X[q & an_c & (X.z0.abs() < 0.5)], "CORTOS sin movimiento"))
    print(line(X[q & an_c & (X.z0.abs() < 0.5) & (X.cx >= 5)], "CORTOS >=5x sin movimiento"))
    print(line(X[q & an_c & (X.z0 <= -1)], "CORTOS tras caída"))
    print(line(X[q & an_c & (X.z0 >= 1)], "CORTOS tras subida"))
X.to_pickle(f"/home/claude/s22/corto_{SIDE}.pkl")
