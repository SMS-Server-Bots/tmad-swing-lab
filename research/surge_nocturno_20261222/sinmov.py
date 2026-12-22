"""¿Anticipa el PUT SURGE cuando el precio del valor NO se ha movido? (idea de Raul, 11/12/2026 10:25)
Scanner EOD (otm_put_volume_z / otm_call_volume_z por valor y sesión, 22/07–04/12/2026) y cierres de Massive.
Grupos fijados antes de mirar (z del día = retorno del día / σ de 20 días):
  put surge (z ≥ 2) SIN movimiento (|z día| < 0,5), tras CAÍDA (≤ −1σ), tras SUBIDA (≥ +1σ); con z ≥ 3; con calls sin
  surge (cz < 1); y el espejo: call surge sin movimiento. Referencia: resto de valor-días.
Resultado desde el cierre del día: exceso sobre beta(60 d) × SPY a 1, 3, 5 y 10 sesiones; magnitud (|retorno 5 d| / σ√5)
y probabilidad de caer ≥ 2σ√5 en 5 sesiones. Universo: valores del Scanner ≥ 5 $ y ≥ 10 M$/día. Se marca si hay
resultados empresariales (8-K 2.02) en los 7 días siguientes. t por día (Newey-West)."""
import glob, sqlite3, sys
import numpy as np, pandas as pd
sys.path.insert(0, "/home/claude/tmad-swing-lab")
from swing_lab.gex_strike_track import nw_t

E = pd.read_sql("select trade_date d, ticker, otm_put_volume_z pz, otm_call_volume_z cz, session_type from snap", sqlite3.connect("/home/claude/hc/eod.sqlite"))
E["pz"] = pd.to_numeric(E.pz, errors="coerce"); E["cz"] = pd.to_numeric(E.cz, errors="coerce")
E = E.dropna(subset=["d", "pz"]).sort_values("session_type").drop_duplicates(["d", "ticker"], keep="last")
m = pd.read_pickle("/home/claude/s22/P.pkl")[["date","ticker","c","v"]]
m = m.drop_duplicates(["date", "ticker"], keep="last")
m = m[m.ticker.isin(set(E.ticker) | {"SPY"})]
C = m.pivot(index="date", columns="ticker", values="c").sort_index(); V = m.pivot(index="date", columns="ticker", values="v").reindex(C.index)
cal = list(C.index); pos = {d: i for i, d in enumerate(cal)}
lr = np.log(C).diff(); sig = lr.rolling(20).std().shift(1)
beta = (lr.rolling(60, min_periods=40).cov(lr["SPY"]).div(lr["SPY"].rolling(60, min_periods=40).var(), axis=0)).clip(0, 4)
liq = (C >= 5) & ((C * V).rolling(20, min_periods=10).mean() >= 10e6)
F = pd.read_csv("/home/claude/s22/edgar.csv.gz", dtype=str)
earn = F[(F.form == "8-K") & F["items"].fillna("").str.contains("2.02", regex=False)].groupby("ticker").filing_date.apply(sorted).to_dict()

rows = []
for r in E.itertuples():
    if r.d not in pos or r.ticker not in C.columns or r.ticker == "SPY": continue
    i = pos[r.d]
    if i < 61 or not liq.iat[i, C.columns.get_loc(r.ticker)]: continue
    c0, cm1, s = C.at[r.d, r.ticker], C[r.ticker].iloc[i - 1], sig.at[r.d, r.ticker]
    if not (np.isfinite(c0) and np.isfinite(cm1) and s > 0): continue
    b = beta.at[r.d, r.ticker]; b = 1.0 if not np.isfinite(b) else b
    rec = dict(d=r.d, t=r.ticker, pz=r.pz, cz=r.cz, z0=np.log(c0 / cm1) / s, sig=s)
    for h in (1, 3, 5, 10):
        if i + h < len(cal):
            ch, sh = C[r.ticker].iloc[i + h], C["SPY"].iloc[i + h]
            rec[f"x{h}"] = (ch / c0 - 1) - b * (sh / C.at[r.d, "SPY"] - 1) if np.isfinite(ch) else np.nan
            if h == 5: rec["r5"] = ch / c0 - 1
        else:
            rec[f"x{h}"] = np.nan
    hi = (pd.Timestamp(r.d) + pd.Timedelta(days=7)).strftime("%Y-%m-%d")
    rec["res"] = any(r.d < x <= hi for x in earn.get(r.ticker, []))
    rows.append(rec)
X = pd.DataFrame(rows)
X["mag5"] = X.r5.abs() / (X.sig * np.sqrt(5)); X["caida5"] = X.r5 <= -2 * X.sig * np.sqrt(5)
X.to_csv("/home/claude/s22/vd.csv.gz", index=False)
print(f"valor-días {len(X)} | sesiones {X.d.nunique()} ({X.d.min()} – {X.d.max()}) | put surge {int((X.pz >= 2).sum())}")

def line(g, et):
    out = [f"{et:<52} n {len(g):>6}"]
    for h in (1, 3, 5, 10):
        x = g[g[f"x{h}"].notna()]; by = x.groupby("d")[f"x{h}"].mean()
        out.append(f"{h}d {x[f'x{h}'].mean()*100:+5.2f} % (t {nw_t(by.values, max(h-1,1)):+.1f})")
    y = g[g.r5.notna()]
    out.append(f"magnitud 5d {y.mag5.mean():.2f} | cae ≥2σ {y.caida5.mean()*100:4.1f} %")
    return " | ".join(out)

base = X[X.pz < 2]
print("\nExceso sobre beta × SPY (a favor de que BAJE si es negativo):")
print(line(base, "referencia (sin put surge)"))
sm = (X.pz >= 2) & (X.z0.abs() < 0.5)
print(line(X[sm], "PUT SURGE SIN movimiento (|z día| < 0,5)"))
print(line(X[sm & ~X.res], "   … sin resultados en 7 días"))
print(line(X[sm & X.res], "   … con resultados en 7 días"))
print(line(X[(X.pz >= 3) & (X.z0.abs() < 0.5)], "   … con z ≥ 3"))
print(line(X[sm & (X.cz < 1)], "   … y calls sin surge (cz < 1)"))
print(line(X[(X.pz >= 2) & (X.z0 <= -1)], "PUT SURGE tras CAÍDA (≤ −1σ)"))
print(line(X[(X.pz >= 2) & (X.z0 >= 1)], "PUT SURGE tras SUBIDA (≥ +1σ)"))
print(line(X[(X.cz >= 2) & (X.z0.abs() < 0.5)], "espejo: CALL SURGE SIN movimiento"))
print(line(X[(X.cz < 2) & (X.pz < 2) & (X.z0.abs() < 0.5)], "referencia: sin surge y sin movimiento"))
g = X[sm].copy(); g["mes"] = g.d.str[:7]
print("\nPUT SURGE sin movimiento por mes (exceso 5d):", (g.groupby("mes").x5.mean() * 100).round(2).to_dict(), g.groupby("mes").size().to_dict())
for lab,q in (("VISTO <=04/12",X.d<="2026-12-04"),("NUEVO >=07/12",X.d>="2026-12-07")):
    print("\n##",lab,X[q].d.nunique(),"sesiones")
    for et,mm in (("referencia",X.pz<2),("PUT SURGE sin mov z>=2",sm),("PUT SURGE sin mov z>=3",(X.pz>=3)&(X.z0.abs()<.5)),("PUT SURGE tras caída",(X.pz>=2)&(X.z0<=-1)),("CALL SURGE sin mov",(X.cz>=2)&(X.z0.abs()<.5)),("CALL SURGE sin mov z>=3",(X.cz>=3)&(X.z0.abs()<.5))): print(line(X[q&mm],et))
