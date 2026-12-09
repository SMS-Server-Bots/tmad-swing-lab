"""¿Deja dinero VENDER opciones cuando están caras? 09/12/2026.
Simulación con las fotos diarias del mapa de calor (IV por contrato y strike, W46–W49) y cierres de Massive.
Para cada valor y sesión S: vencimiento más cercano con 4–10 días; strike ATM (el más cercano al cierre de S);
alas al strike disponible más cercano a ±2 × movimiento implícito (0,8 × IV × √(días/365)). Cada pata se valora
con Black-Scholes y SU propia IV (incluye la sonrisa/skew). Se vende al cierre de S y se liquida al vencimiento
(cierre del último día de mercado ≤ vencimiento).
  - straddle corto: crédito − |S_venc − K|          (riesgo ilimitado)
  - mariposa de hierro corta (iron fly): straddle corto + alas compradas (pérdida máxima = ancho − crédito)
Costes: fracción c del valor de las patas al entrar (0 %, 5 %, 10 %); nada a la salida (vencen).
Muestras: (A) sin resultados entre S y el vencimiento; (B) resultados (la sesión anterior al anuncio; vencimiento
que cubre la reacción). Filtro de desplome: valor JOVEN o con dilución (emisión/registro/PIPE) en los 90 días previos.
Significación: media por sesión y t entre sesiones (las operaciones del mismo día están correlacionadas)."""
import sqlite3, glob, zlib, json, sys, math
import numpy as np, pandas as pd
from scipy.stats import norm

sys.path.insert(0, "/home/claude/tmad-swing-lab")
from swing_lab.gex_strike_track import nw_t

W = 2.0          # alas a ±W × movimiento implícito
MIN_OI = 100     # OI mínimo en el strike ATM (calls + puts)

m = pd.read_pickle("/home/claude/data/massive/all.pkl")[["date", "ticker", "c", "v"]]
ex = pd.concat(pd.read_csv(f, usecols=["date", "ticker", "c", "v"]) for f in glob.glob("/tmp/labtest2/massive/grouped_daily_2026-1[12].csv.gz"))
m = pd.concat([m, ex]).drop_duplicates(["date", "ticker"], keep="last")
Cl = m.pivot(index="date", columns="ticker", values="c").sort_index()
Vo = m.pivot(index="date", columns="ticker", values="v").sort_index().reindex(Cl.index)
cal = list(Cl.index); pos = {d: i for i, d in enumerate(cal)}
lr = np.log(Cl).diff(); rv20 = lr.rolling(20).std() * np.sqrt(252)
last = cal[-1]

# JOVEN: aparece ≥ 25 sesiones después del inicio de los datos, o no era líquido (≥ 5 $, ≥ 10 M$/día) 135 sesiones antes
dv = (Cl * Vo).rolling(20, min_periods=10).mean()
liq = (Cl >= 5) & (dv >= 10e6)
first = Cl.notna().idxmax()
def joven(t, sd):
    i = pos[sd]
    if cal.index(first[t]) >= 25: return True
    return not bool(liq[t].iloc[i - 135]) if i >= 135 else False

# dilución 90 días (mismas formas que sec_dilution)
EFF = {"424B1", "424B4", "424B5", "424B7"}
REG = {"S-1", "S-1/A", "F-1", "F-1/A", "S-3", "S-3/A", "F-3", "F-3/A"}
F = pd.read_csv("/home/claude/sec_data/edgar_filings.csv.gz", dtype=str)
pipe = (F.form == "8-K") & F["items"].fillna("").str.contains("3.02", regex=False)
D = F[F.form.isin(EFF | REG) | pipe][["ticker", "filing_date"]]
dil = D.groupby("ticker").filing_date.apply(lambda s: sorted(s)).to_dict()
def diluye(t, sd):
    lo = (pd.Timestamp(sd) - pd.Timedelta(days=90)).strftime("%Y-%m-%d")
    return any(lo <= f_ <= sd for f_ in dil.get(t, []))

# resultados: 8-K 2.02 + eventos del estudio de resultados (fecha de reacción R)
E2 = F[(F.form == "8-K") & F["items"].fillna("").str.contains("2.02", regex=False)][["ticker", "filing_date"]]
ed = E2.groupby("ticker").filing_date.apply(lambda s: sorted(s)).to_dict()
EV = pd.read_csv("/home/claude/tmad-swing-lab/research/movimiento_implicito_20261208/eventos.csv")
evS = {(r.ticker, r.S): r.R for r in EV.itertuples()}

def bs(S, K, T, s, call):
    if T <= 0 or s <= 0: return max(S - K, 0) if call else max(K - S, 0)
    d1 = (math.log(S / K) + 0.5 * s * s * T) / (s * math.sqrt(T)); d2 = d1 - s * math.sqrt(T)
    return S * norm.cdf(d1) - K * norm.cdf(d2) if call else K * norm.cdf(-d2) - S * norm.cdf(-d1)

def settle_close(t, E):
    ds = [d for d in cal if d <= E]
    return Cl.at[ds[-1], t] if ds else np.nan

snap = {}
for fpath in sorted(glob.glob("/home/claude/flowdata/2026-W*/flow_*.sqlite")):
    con = sqlite3.connect(f"file:{fpath}?mode=ro", uri=True)
    for t, side, sd, blob in con.execute("select ticker, side, session_date, contracts_blob from option_heatmap_snapshots where session_date >= '2026-11-06'"):
        snap[(t, sd, side)] = blob
    con.close()
print("fotos:", len(snap))

recs = []
for (t, sd, side) in list(snap.keys()):
    if side != "call" or (t, sd, "put") not in snap or t not in Cl.columns or sd not in pos: continue
    spot = Cl.at[sd, t]
    if not np.isfinite(spot) or spot < 5: continue
    c = pd.DataFrame(json.loads(zlib.decompress(snap[(t, sd, "call")])))
    p = pd.DataFrame(json.loads(zlib.decompress(snap[(t, sd, "put")])))
    for d_ in (c, p):
        if len(d_) and d_.impliedVolatility.median() > 5: d_["impliedVolatility"] /= 100
    c = c[(c.impliedVolatility > 0.05) & (c.impliedVolatility < 5)]; p = p[(p.impliedVolatility > 0.05) & (p.impliedVolatility < 5)]
    R = evS.get((t, sd))
    if R is not None:   # resultados: vencimiento que cubre la reacción
        need = (pd.Timestamp(R) - pd.Timestamp(sd)).days
        dts = sorted(set(c.dte) & set(p.dte)); dts = [x for x in dts if need <= x <= 10]
        kind = "resultados"
    else:
        dts = sorted(x for x in set(c.dte) & set(p.dte) if 4 <= x <= 10)
        kind = "normal"
    if not dts: continue
    dte = dts[0]
    E = (pd.Timestamp(sd) + pd.Timedelta(days=int(dte))).strftime("%Y-%m-%d")
    if E > last: continue
    if kind == "normal" and any(sd <= f_ <= E for f_ in ed.get(t, [])): continue
    agg = {"impliedVolatility": "mean", "openInterest": "sum"}
    cc = c[c.dte == dte].groupby("strike").agg(agg); pp = p[p.dte == dte].groupby("strike").agg(agg)
    ks = sorted(set(cc.index) & set(pp.index))
    if len(ks) < 5: continue
    K0 = min(ks, key=lambda k: abs(k - spot))
    if abs(K0 / spot - 1) > 0.05: continue
    oi = cc.at[K0, "openInterest"] + pp.at[K0, "openInterest"]
    if oi < MIN_OI: continue
    T = dte / 365
    sc, sp = cc.at[K0, "impliedVolatility"], pp.at[K0, "impliedVolatility"]
    iv = (sc + sp) / 2
    mv = 0.8 * iv * math.sqrt(T)
    Kc = min([k for k in cc.index if k > K0] or [np.nan], key=lambda k: abs(k - spot * (1 + W * mv)))
    Kp = min([k for k in pp.index if k < K0] or [np.nan], key=lambda k: abs(k - spot * (1 - W * mv)))
    if not (np.isfinite(Kc) and np.isfinite(Kp)): continue
    C0, P0 = bs(spot, K0, T, sc, True), bs(spot, K0, T, sp, False)
    Cw, Pw = bs(spot, Kc, T, cc.at[Kc, "impliedVolatility"], True), bs(spot, Kp, T, pp.at[Kp, "impliedVolatility"], False)
    SE = settle_close(t, E)
    if not np.isfinite(SE): continue
    pay_str = abs(SE - K0)
    pay_fly = pay_str - max(SE - Kc, 0) - max(Kp - SE, 0)
    i = pos[sd]
    recs.append(dict(ticker=t, S=sd, E=E, kind=kind, dte=dte, spot=spot, iv=iv, mv=mv,
                     rv20=rv20.at[sd, t], vrp=rv20.at[sd, t] / iv if iv > 0 else np.nan,
                     cred_str=C0 + P0, legs_str=C0 + P0, pay_str=pay_str,
                     cred_fly=C0 + P0 - Cw - Pw, legs_fly=C0 + P0 + Cw + Pw, pay_fly=pay_fly,
                     width=max(Kc - K0, K0 - Kp), move=abs(SE / spot - 1),
                     joven=joven(t, sd), diluye=diluye(t, sd)))
X = pd.DataFrame(recs)
X["riesgo"] = X.joven | X.diluye
X.to_csv("/home/claude/tmad-swing-lab/research/venta_prima_20261209/simulacion.csv", index=False)
print("operaciones:", len(X), X.kind.value_counts().to_dict(), "sesiones", X.S.nunique(), "| riesgo de desplome:", int(X.riesgo.sum()))

def resumen(Y, etiqueta):
    out = []
    for cst in (0.0, 0.05, 0.10):
        for k, cred, legs, pay in (("straddle", "cred_str", "legs_str", "pay_str"), ("iron fly", "cred_fly", "legs_fly", "pay_fly")):
            pnl = Y[cred] - cst * Y[legs] - Y[pay]                      # en $ por acción
            if k == "straddle":
                base = Y[cred]                                           # % del crédito cobrado
            else:
                base = (Y["width"] - Y[cred] + cst * Y[legs]).clip(lower=1e-9)   # % del riesgo máximo (capital)
            r = pnl / base
            g = r.groupby(Y.S).mean()
            out.append(f"  coste {int(cst*100):>2} % | {k:<8} | n {len(Y):>5} | media {r.mean()*100:+6.1f} % | mediana {r.median()*100:+6.1f} % | "
                       f"gana {(r > 0).mean()*100:3.0f} % | peor 1 % {np.percentile(r, 1)*100:+7.1f} % | t sesiones {nw_t(g.values, 2):+.1f} ({len(g)})")
    print(f"\n{etiqueta}\n" + "\n".join(out))

N = X[X.kind == "normal"].copy()
N["q"] = N.groupby("S").vrp.transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False) + 1)
print("\nmovimiento real / implícito (mediana):", round((N.move / N.mv).median(), 2), "normal |",
      round((X[X.kind == 'resultados'].move / X[X.kind == 'resultados'].mv).median(), 2), "resultados")
resumen(N, "A) SIN RESULTADOS — todos (straddle: % del crédito; iron fly: % del riesgo máximo)")
resumen(N[N.q == 1], "A1) SIN RESULTADOS — quintil BAJO de RV20/IV (opciones más caras)")
resumen(N[(N.q == 1) & ~N.riesgo], "A2) quintil BAJO y SIN riesgo de desplome (ni joven ni dilución)")
resumen(N[N.q == 5], "A3) quintil ALTO de RV20/IV (opciones a precio justo: NO vender)")
resumen(N[N.riesgo], "A4) solo valores con riesgo de desplome (joven o dilución)")
Rr = X[X.kind == "resultados"]
resumen(Rr, "B) RESULTADOS — todos")
resumen(Rr[~Rr.riesgo], "B1) RESULTADOS sin riesgo de desplome")
